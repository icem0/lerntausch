/**
 * The **card of the child** -- ``custom:lerntausch-child-card`` (AP90).
 *
 * This is the surface a child looks at every day, and it is built for one
 * moment: *the child opens the tablet and answers one task*. Everything else
 * is secondary and must not get in the way.
 *
 * The card is a **Lit element** (AP89): the render is reactive, the input
 * keeps its focus while the state changes, and the animations are real CSS
 * instead of a string that is written into the shadow root again and again.
 *
 * What it shows:
 *
 * * the head -- the child, its class, its **level**, its **points** and its
 *   **streak** (the days in a row);
 * * the progress -- the bar towards the next level;
 * * the **task** -- the picture, the question, the options of a multiple
 *   choice task as big tiles, or the number field;
 * * the **state** -- what the rotation waits for: a confirmation of a parent,
 *   a lockout with its countdown, an expired task, or "all done";
 * * the **exercise** -- how far the child is, and what it brings;
 * * the **badges** it has earned.
 *
 * The data comes from one command (``lerntausch/get_dashboard``) and from the
 * entity attributes of the status sensor -- never from a task payload that
 * could carry the answer.
 */

import { css, html, nothing, type TemplateResult } from "lit";

import { childIdOfEntity } from "../card-child";
import { subjectLabel } from "../card-subject";
import type { CardConfig, Hass } from "../card-model";
import { CHILD_CARD_EDITOR } from "../dashboard/child-card-editor";
import { stubConfig } from "../dashboard/dashboard-config";
import { pinUnlocked, rememberUnlock } from "../card-pin";
import {
  LernTauschElement,
  type DashboardBadge,
  type DashboardChallenge,
  type DashboardDocument,
} from "../ui/base-element";
import { base, tokens } from "../ui/theme";
import { buildChildView, type ChildView } from "./child-view";

/** The type of the card, which doubles as the custom element's tag name. */
export const CHILD_CARD_TYPE = "lerntausch-child-card";

/** The configuration the child card takes. */
export interface ChildCardConfig extends CardConfig {
  /** The status sensor of the child (the dropdown of the editor). */
  child_entity?: string;
}

/** The styles of the child card. */
const cardStyles = css`
    :host {
      display: block;
    }

    .note {
      padding: 10px 14px;
      border-radius: var(--lt-radius-small);
      background: color-mix(in srgb, var(--lt-warning) 16%, var(--lt-surface));
      color: var(--lt-text);
      font-size: 0.9rem;
    }

    .head {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .avatar {
      display: grid;
      place-items: center;
      width: 48px;
      height: 48px;
      border-radius: 50%;
      background: linear-gradient(135deg, var(--lt-primary), var(--lt-accent));
      color: var(--lt-on-primary);
      font-weight: 700;
      font-size: 1.05rem;
      letter-spacing: 0.02em;
    }

    .who {
      flex: 1;
      min-width: 0;
    }

    .name {
      font-size: 1.25rem;
      font-weight: 700;
      color: var(--lt-text);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .sub {
      color: var(--lt-text-muted);
      font-size: 0.9rem;
    }

    .score {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 2px;
    }

    .level {
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--lt-primary);
      color: var(--lt-on-primary);
      font-size: 0.85rem;
      font-weight: 700;
    }

    .points {
      color: var(--lt-text-muted);
      font-size: 0.85rem;
      font-variant-numeric: tabular-nums;
    }

    .streak {
      align-self: flex-start;
      padding: 4px 12px;
      border-radius: 999px;
      background: var(--lt-surface-alt);
      color: var(--lt-text);
      font-size: 0.9rem;
      font-weight: 600;
    }

    .progress {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .bar {
      height: 10px;
      border-radius: 999px;
      background: var(--lt-surface-alt);
      overflow: hidden;
    }

    .bar.small {
      height: 6px;
    }

    .fill {
      height: 100%;
      border-radius: 999px;
      background: linear-gradient(90deg, var(--lt-primary), var(--lt-accent));
      transition: width 400ms ease;
    }

    .progress-note {
      display: flex;
      color: var(--lt-text-muted);
      font-size: 0.85rem;
      font-variant-numeric: tabular-nums;
    }

    .spacer {
      flex: 1;
    }

    .task {
      display: flex;
      flex-direction: column;
      gap: 12px;
      padding: 16px;
      border-radius: var(--lt-radius-small);
      background: var(--lt-surface-alt);
    }

    .task-image {
      width: 100%;
      max-height: 240px;
      object-fit: contain;
      border-radius: var(--lt-radius-small);
    }

    .solution-hint {
      font-size: 0.95rem;
      color: var(--lt-text-muted);
    }

    .tip {
      padding: 10px 12px;
      border-radius: var(--lt-radius-small);
      background: var(--lt-surface);
      color: var(--lt-text);
    }

    .tip-button {
      align-self: flex-start;
    }

    .question {
      font-size: 1.45rem;
      font-weight: 600;
      line-height: 1.35;
      color: var(--lt-text);
    }

    .options {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .option {
      display: flex;
      align-items: center;
      gap: 12px;
      width: 100%;
      text-align: left;
      overflow-wrap: anywhere;
      background: var(--lt-surface);
      color: var(--lt-text);
      border: 1px solid var(--lt-border);
    }

    .option .key {
      display: grid;
      place-items: center;
      width: 32px;
      height: 32px;
      flex: none;
      border-radius: 50%;
      background: var(--lt-primary);
      color: var(--lt-on-primary);
      font-size: 0.9rem;
      font-weight: 700;
    }

    .answer {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }

    /* On a very narrow card the button goes below the field instead of squeezing it. */
    .answer input {
      flex: 1 1 140px;
    }

    .answer button {
      flex: 0 1 auto;
    }

    .task-meta {
      display: flex;
      gap: 16px;
      color: var(--lt-text-muted);
      font-size: 0.85rem;
    }

    .state {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 14px 16px;
      border-radius: var(--lt-radius-small);
      background: var(--lt-surface-alt);
    }

    .state .icon {
      font-size: 1.6rem;
      line-height: 1;
    }

    .state-title {
      font-weight: 600;
      color: var(--lt-text);
    }

    .state-hint {
      color: var(--lt-text-muted);
      font-size: 0.9rem;
    }

    .state.waiting {
      background: color-mix(in srgb, var(--lt-warning) 16%, var(--lt-surface));
    }

    .state.refused {
      background: color-mix(in srgb, var(--lt-error) 14%, var(--lt-surface));
    }

    .state.locked {
      background: color-mix(in srgb, var(--lt-text-muted) 16%, var(--lt-surface));
    }

    .exercise {
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 14px 16px;
      border-radius: var(--lt-radius-small);
      background: var(--lt-surface-alt);
    }

    .tag {
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--lt-surface);
      color: var(--lt-text-muted);
      font-size: 0.75rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    .exercise-name {
      font-weight: 600;
      color: var(--lt-text);
    }

    .exercise-count {
      color: var(--lt-text-muted);
      font-size: 0.9rem;
      font-variant-numeric: tabular-nums;
    }

    .reward {
      color: var(--lt-text-muted);
      font-size: 0.9rem;
    }

    .grades {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .grade {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 999px;
      background: var(--lt-surface-alt);
      color: var(--lt-text);
      font-size: 0.9rem;
      font-weight: 600;
    }

    .grade.improved {
      background: color-mix(in srgb, var(--lt-success) 22%, var(--lt-surface));
      color: var(--lt-success);
      animation: lt-grade-glow 1.6s ease-in-out infinite alternate;
    }

    .grades-empty {
      font-size: 0.9rem;
    }

    @keyframes lt-grade-glow {
      from {
        box-shadow: 0 0 0 0 color-mix(in srgb, var(--lt-success) 45%, transparent);
      }
      to {
        box-shadow: 0 0 12px 3px color-mix(in srgb, var(--lt-success) 45%, transparent);
      }
    }

    .badges {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .badge {
      display: grid;
      place-items: center;
      width: 40px;
      height: 40px;
      border-radius: 50%;
      background: var(--lt-surface-alt);
      color: var(--lt-warning);
    }

    .badges-empty {
      font-size: 0.9rem;
    }

    .verdict {
      padding: 12px 16px;
      border-radius: var(--lt-radius-small);
      font-weight: 700;
      text-align: center;
    }

    .verdict.correct {
      background: color-mix(in srgb, var(--lt-success) 18%, var(--lt-surface));
      color: var(--lt-success);
    }

    .verdict.wrong {
      background: color-mix(in srgb, var(--lt-error) 16%, var(--lt-surface));
      color: var(--lt-error);
    }

    .celebrate {
      position: fixed;
      inset: 0;
      pointer-events: none;
      background: radial-gradient(
        circle at 50% 40%,
        color-mix(in srgb, var(--lt-success) 35%, transparent),
        transparent 60%
      );
      animation: lt-fade 1.4s ease forwards;
    }

    @keyframes lt-fade {
      from {
        opacity: 1;
      }
      to {
        opacity: 0;
      }
    }
`;

/**
 * The card of the child.
 *
 * The card speaks for **one** child: the one its configuration names. A child
 * that opens the dashboard sees their own card (the backend names them in the
 * document); a parent may put the card of a child on their own dashboard.
 */
export class LernTauschChildCard extends LernTauschElement {
  /** The reactive properties of the card. */
  static properties = {
    ...LernTauschElement.properties,
    _config: { state: true },
    _verdict: { state: true },
    _draft: { state: true },
    _tip: { state: true },
    _unlocked: { state: true },
    _celebrate: { state: true },
  };

  /** The configuration of the card. */
  private _config: ChildCardConfig = {};

  /** The verdict of the last answer ("correct" or "wrong"). */
  private _verdict?: "correct" | "wrong";

  /** What the child has typed so far. */
  private _draft = "";

  /** The tip the child asked for, with the challenge it belongs to. */
  private _tip?: { challenge: string; text: string };

  /** Whether the PIN gate is open. */
  private _unlocked = true;

  /** Whether the success animation runs. */
  private _celebrate = false;

  /** The challenge the child answered for (the verdict belongs to it). */
  private _answeredChallenge?: string;

  /** The timer that ends the celebration. */
  private _celebrateTimer?: number;

  static override styles = [tokens, base, cardStyles];

  /** The configuration of the card, normalised. */
  get config(): ChildCardConfig {
    return this._config;
  }

  /** The editor of the card: the children by name (``child-card-editor.ts``). */
  static getConfigElement(): HTMLElement {
    return document.createElement(CHILD_CARD_EDITOR);
  }

  /** A new card: the only child, or "automatic" when there are several. */
  static getStubConfig(hass?: Hass): Record<string, unknown> {
    return { ...stubConfig(hass) };
  }

  protected _onConfig(config: unknown): void {
    const raw = (config || {}) as Record<string, unknown>;
    this._config = {
      child_entity: text(raw.child_entity),
      child_id: text(raw.child_id),
      pin: text(raw.pin),
      title: text(raw.title),
    };
    this._unlocked = pinUnlocked(this._config);
  }

  protected override hassChanged(): void {
    const entity = this._config.child_entity;
    const entry = entity ? this.hass?.entities?.[entity]?.config_entry_id : undefined;
    if (typeof entry === "string") this._entryId = entry;
  }

  /** The child the card shows: the one the document names, or the configured one. */
  private _child(): DashboardDocument | undefined {
    const document = this._document;
    if (!document) return undefined;
    if (document.role === "child") return document;
    const children = document.children || [];
    const wanted = this._wantedChildId();
    if (wanted) return children.find((one) => one.child_id === wanted);
    // Nothing chosen ("automatic") and the account is a parent's: with one
    // child there is nothing to choose; with several the card asks.
    if (!this._config.child_entity && children.length === 1) return children[0];
    return undefined;
  }

  /**
   * Why the card cannot show a child, or nothing when it can.
   *
   * Before, a card that named no child -- or a ``sensor.anna_status`` that
   * does not exist -- showed "no open task, all done!", which reads as if
   * everything worked.
   */
  private _missingChild(): string | undefined {
    const document = this._document;
    if (!document || document.role === "child" || this._child()) return undefined;
    const { strings } = this.text;
    const entity = this._config.child_entity;
    if (entity && !this.hass?.entities?.[entity]) {
      return `${entity}: ${strings.unknownChild}`;
    }
    return (document.children || []).length ? strings.chooseChild : strings.noChildren;
  }

  /** The id of the child the configuration names. */
  private _wantedChildId(): string | undefined {
    if (this._config.child_id) return this._config.child_id;
    const entity = this._config.child_entity;
    if (!entity) return undefined;
    return childIdOfEntity(this.hass, entity);
  }

  /** The view the card renders. */
  private _view(): ChildView {
    const { phases } = this.text;
    return buildChildView(this._child(), phases, this.language());
  }

  override render(): TemplateResult {
    if (!this._unlocked) return this._renderPin();
    const missing = this._missingChild();
    if (missing) {
      return html`<ha-card><div class="lt"><div class="note" role="status">${missing}</div></div></ha-card>`;
    }
    const view = this._view();
    return html`
      <ha-card>
        <div class="lt">
          ${this._note ? html`<div class="note">${this._note}</div>` : nothing}
          ${this._renderHead(view)}
          ${this._renderProgress(view)}
          ${this._renderTask(view)}
          ${this._renderFeedback()}
          ${this._renderState(view)}
          ${this._renderExercise(view)}
          ${this._renderGrades(view)}
          ${this._renderBadges(view)}
        </div>
      </ha-card>
      ${this._celebrate ? html`<div class="celebrate" aria-hidden="true"></div>` : nothing}
    `;
  }

  /** The head: the child, its level, its points and its streak. */
  private _renderHead(view: ChildView): TemplateResult {
    const { strings } = this.text;
    const name = view.name || this._config.title || "";
    return html`
      <div class="head">
        <div class="avatar" aria-hidden="true">${initials(name)}</div>
        <div class="who">
          <div class="name">${name}</div>
          <div class="sub">
            ${view.grade !== undefined ? `${strings.class} ${view.grade}` : ""}
            ${view.schoolType ? ` · ${view.schoolType}` : ""}
          </div>
        </div>
        <div class="score">
          <span class="level">${strings.level} ${view.level}</span>
          <span class="points">${view.points} ${strings.points}</span>
        </div>
      </div>
      ${view.streak > 0
        ? html`<div class="streak">🔥 ${view.streak} ${strings.streakDays}</div>`
        : nothing}
    `;
  }

  /** The bar towards the next level. */
  private _renderProgress(view: ChildView): TemplateResult {
    const { strings } = this.text;
    const percent = Math.round(view.levelProgress * 100);
    return html`
      <div class="progress">
        <div
          class="bar"
          role="progressbar"
          aria-valuemin="0"
          aria-valuemax="100"
          aria-valuenow=${percent}
          aria-label=${strings.level}
        >
          <div class="fill" style="width: ${percent}%"></div>
        </div>
        <div class="progress-note">
          ${view.levelNeeded > 0
            ? html`${view.levelInto} / ${view.levelNeeded} ${strings.points}`
            : html`${strings.level} ${view.level}`}
          <span class="spacer"></span>
          ${view.goal > 0
            ? html`${strings.today}: ${view.today} / ${view.goal}`
            : html`${strings.today}: ${view.today}`}
        </div>
      </div>
    `;
  }

  /** The task: the picture, the question and the answer. */
  private _renderTask(view: ChildView): TemplateResult {
    const { strings } = this.text;
    const challenge = view.challenge;
    // The state below says what the child waits for ("all done", a lockout,
    // a waiting approval). A second "no open task" line above it only spoke
    // against the real state.
    if (!challenge) return html``;
    const options = challenge.options?.length
      ? html`
          <div class="options">
            ${challenge.options.map(
              (option, index) => html`
                <button
                  class="option"
                  data-answer=${option}
                  ?disabled=${this._busy}
                  @click=${() => this._submit(option)}
                >
                  <span class="key">${String.fromCharCode(65 + index)}</span>
                  <span>${option}</span>
                </button>
              `,
            )}
          </div>
        `
      : html`
          <form class="answer" @submit=${(event: Event) => this._onSubmit(event)}>
            <input
              data-input="answer"
              inputmode=${challenge.kind === "math" ? "numeric" : "text"}
              enterkeyhint="send"
              autocomplete="off"
              autocapitalize="off"
              autocorrect="off"
              spellcheck="false"
              aria-label=${strings.answer}
              placeholder=${strings.answer}
              .value=${this._draft}
              ?disabled=${this._busy}
              @input=${(event: Event) =>
                (this._draft = (event.target as HTMLInputElement).value)}
            />
            <button type="submit" ?disabled=${this._busy}>${strings.submit}</button>
          </form>
        `;
    return html`
      <div class="task">
        ${challenge.image
          ? html`<img class="task-image" src=${challenge.image} alt="" />`
          : nothing}
        <div class="question">${challenge.question}</div>
        ${challenge.solution_hint
          ? html`<div class="solution-hint">${challenge.solution_hint}</div>`
          : nothing}
        ${options}
        ${this._renderTip(challenge)}
        <div class="task-meta">
          ${view.attemptsUsed !== undefined &&
          view.attemptsUsed !== null &&
          view.maxAttempts !== undefined &&
          view.maxAttempts !== null
            ? html`<span
                >${strings.attempts} ${view.attemptsUsed + 1}/${view.maxAttempts}</span
              >`
            : nothing}
          ${view.remainingMinutes !== undefined
            ? html`<span>${strings.remaining} ${view.remainingMinutes} min</span>`
            : nothing}
        </div>
      </div>
    `;
  }

  /** The "Give me a tip" button, or the tip once the child asked for it. */
  private _renderTip(challenge: DashboardChallenge): TemplateResult | typeof nothing {
    if (this._tip?.challenge === challenge.id) {
      return html`<div class="tip" role="note">💡 ${this._tip.text}</div>`;
    }
    if (!challenge.has_tip) return nothing;
    return html`<button
      class="tip-button"
      data-action="tip"
      ?disabled=${this._busy}
      @click=${() => void this._askTip(challenge.id)}
    >
      💡 ${this.text.strings.giveTip}
    </button>`;
  }

  /** Fetch the tip of the open challenge; it stays visible until the challenge changes. */
  private async _askTip(challengeId: string): Promise<void> {
    const hass = this.hass;
    if (!hass) return;
    await this.run(async () => {
      const result = (await hass.callWS(
        this.message({ type: "lerntausch/get_tip", challenge_id: challengeId }),
      )) as { tip?: string } | undefined;
      if (result?.tip) this._tip = { challenge: challengeId, text: result.tip };
    });
  }

  /** The state of the rotation: what the child waits for. */
  private _renderState(view: ChildView): TemplateResult {
    const { strings } = this.text;
    if (view.awaitingApproval) {
      return html`
        <div class="state waiting" role="status">
          <span class="icon">⏳</span>
          <div>
            <div class="state-title">${strings.awaitingApproval}</div>
            <div class="state-hint">${strings.awaitingApprovalHint}</div>
          </div>
        </div>
      `;
    }
    if (view.denied) {
      return html`
        <div class="state refused" role="status">
          <span class="icon">✋</span>
          <div>
            <div class="state-title">${strings.denied}</div>
            <div class="state-hint">${strings.deniedHint}</div>
          </div>
        </div>
      `;
    }
    if (view.locked) {
      return html`
        <div class="state locked" role="status">
          <span class="icon">⏳</span>
          <div>
            <div class="state-title">${strings.locked}</div>
            ${view.lockedUntil
              ? html`<div class="state-hint">${formatTime(view.lockedUntil)}</div>`
              : nothing}
          </div>
        </div>
      `;
    }
    if (view.expired) {
      return html`
        <div class="state expired" role="status">
          <span class="icon">⌛</span>
          <div>
            <div class="state-title">${strings.expired}</div>
            <div class="state-hint">${strings.expiredHint}</div>
          </div>
        </div>
      `;
    }
    if (view.idle) {
      return html`
        <div class="state done" role="status">
          <span class="icon">🎉</span>
          <div>
            <div class="state-title">${strings.allDone}</div>
          </div>
        </div>
      `;
    }
    return html``;
  }

  /** The exercise the child is working on and what it brings. */
  private _renderExercise(view: ChildView): TemplateResult {
    const { strings } = this.text;
    const exercise = view.exercise;
    if (!exercise) return html``;
    const percent = exercise.count
      ? Math.round((100 * exercise.right) / exercise.count)
      : 0;
    return html`
      <div class="exercise">
        <div class="row">
          <span class="tag">${strings.exercise}</span>
          <span class="exercise-name">${exercise.name}</span>
          <span class="spacer"></span>
          <span class="exercise-count"
            >${exercise.grade !== null && exercise.grade !== undefined
              ? `${strings.grade} ${exercise.grade}`
              : `${exercise.right}/${exercise.count} ${strings.exerciseProgress}`}</span
          >
        </div>
        <div class="bar small">
          <div class="fill" style="width: ${percent}%"></div>
        </div>
        ${view.reward
          ? html`<div class="reward">${strings.reward}: ${view.reward}</div>`
          : nothing}
      </div>
    `;
  }

  /**
   * The subject grades of the child (v0.20.0).
   *
   * Every subject the child has finished a run in gets its **average** grade;
   * a subject whose last run was better than the one before glows -- that is
   * the effect the parent asked for.
   */
  private _renderGrades(view: ChildView): TemplateResult {
    const { strings } = this.text;
    if (!view.subjects.length) {
      return html`<div class="muted grades-empty">${strings.noGrades}</div>`;
    }
    return html`
      <div class="grades" role="list" aria-label=${strings.grades}>
        ${view.subjects.map(
          (one) => html`
            <span class="grade ${one.improved ? "improved" : ""}" role="listitem">
              <span>${subjectLabel(one.subject, this.language())}</span>
              <span>${strings.grade} ${one.grade.toFixed(2)}</span>
              ${one.improved ? html`<span aria-label=${strings.gradeImproved}>✨</span>` : nothing}
            </span>
          `,
        )}
      </div>
    `;
  }

  /** The badges the child has earned. */
  private _renderBadges(view: ChildView): TemplateResult {
    const { strings } = this.text;
    if (!view.badges.length) {
      return html`<div class="muted badges-empty">${strings.noBadges}</div>`;
    }
    return html`
      <div class="badges">
        ${view.badges.map(
          (badge) => html`
            <span class="badge" title=${badge.id} role="img" aria-label=${badge.id}>
              <ha-icon icon=${badge.icon} aria-hidden="true"></ha-icon>
            </span>
          `,
        )}
      </div>
    `;
  }

  /** The verdict of the last answer and the errors. */
  private _renderFeedback(): TemplateResult {
    const { strings } = this.text;
    return html`
      ${this._verdict
        ? html`<div
            class="verdict ${this._verdict}"
            role="status"
            aria-live="polite"
          >
            ${this._verdict === "correct" ? strings.correct : strings.wrong}
          </div>`
        : nothing}
      ${this._error
        ? html`<div class="error" role="alert">${strings.error}: ${this._error}</div>`
        : nothing}
    `;
  }

  /** The PIN gate: the card shows nothing before it is opened. */
  private _renderPin(): TemplateResult {
    const { strings } = this.text;
    return html`
      <ha-card>
        <div class="lt">
          <form class="answer" @submit=${(event: Event) => this._onPin(event)}>
            <input
              data-input="pin"
              type="password"
              inputmode="numeric"
              autocomplete="off"
              aria-label=${strings.pin}
              placeholder=${strings.pin}
            />
            <button type="submit">${strings.unlock}</button>
          </form>
          ${this._error
            ? html`<div class="error" role="alert">${this._error}</div>`
            : nothing}
        </div>
      </ha-card>
    `;
  }

  /** The form of the answer was submitted. */
  private _onSubmit(event: Event): void {
    event.preventDefault();
    void this._submit(this._draft);
  }

  /** The PIN was typed. */
  private _onPin(event: Event): void {
    event.preventDefault();
    const form = event.target as HTMLFormElement | null;
    const input = form?.querySelector<HTMLInputElement>('[data-input="pin"]');
    if (!input) return;
    if (!this._config.pin || input.value !== this._config.pin) {
      this._error = this.text.strings.wrongPin;
      return;
    }
    this._unlocked = true;
    this._error = undefined;
    rememberUnlock(this._config);
    void this._start();
  }

  /** Send the answer of the child. */
  private async _submit(answer: string): Promise<void> {
    const challenge = this._child()?.challenge;
    const trimmed = answer.trim();
    if (!challenge || !trimmed) return;
    this._answeredChallenge = challenge.id;
    this._verdict = undefined;
    await this.run(async () => {
      await this.call({
        type: "lerntausch/submit_answer",
        challenge_id: challenge.id,
        answer: trimmed,
      });
      this._draft = "";
    });
  }

  /**
   * The lifecycle events tell the card whether the answer was right.
   *
   * The answer itself does not say: the backend answers with an
   * acknowledgement, and the **verdict** comes with the ``graded`` event of
   * the challenge the card has just answered for. A card that guessed would
   * tell a child "Richtig!" after a wrong answer -- so it waits for the event.
   */
  protected override _onEvent(message: unknown): void {
    const event = message as {
      event?: string;
      challenge_id?: string;
      correct?: boolean;
    };
    if (
      event?.event === "graded" &&
      event.challenge_id === this._answeredChallenge
    ) {
      this._verdict = event.correct === true ? "correct" : "wrong";
      if (event.correct === true) this._celebrateNow();
    }
    super._onEvent(message);
  }

  /** Show the success animation for a moment. */
  private _celebrateNow(): void {
    this._celebrate = true;
    if (this._celebrateTimer) window.clearTimeout(this._celebrateTimer);
    this._celebrateTimer = window.setTimeout(() => {
      this._celebrate = false;
      this._celebrateTimer = undefined;
    }, 1400);
  }

  override disconnectedCallback(): void {
    if (this._celebrateTimer) {
      window.clearTimeout(this._celebrateTimer);
      this._celebrateTimer = undefined;
    }
    super.disconnectedCallback();
  }
}

/** The initials of a name, for the avatar. */
export function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "?";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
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

/** Read a text field of a configuration. */
function text(value: unknown): string | undefined {
  if (typeof value !== "string") return undefined;
  const trimmed = value.trim();
  return trimmed || undefined;
}

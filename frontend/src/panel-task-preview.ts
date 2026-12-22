/**
 * The preview of one task in the task table: how the child card shows it.
 *
 * It opens right below the row of the task: the picture, the question, the
 * solution hint, the options of a choice task (or the answer field) and the
 * tip button when the task has a tip. The words on the buttons are the ones of
 * the child card. What belongs to the parent only -- the title, the id, the
 * tip -- stands beside the card and never inside it. Nothing is saved.
 */

import { escapeHtml } from "./card-model";
import { taskImage } from "./child-card/child-view";
import type { PanelTaskRow } from "./panel-model";
import type { PanelStrings } from "./panel-strings";
import { textFor } from "./ui/i18n";

/** The options of a choice task, lettered as on the child card -- or the answer field. */
function answerArea(task: PanelTaskRow, answer: string, submit: string): string {
  if (task.options.length) {
    const options = task.options
      .map(
        (option, index) =>
          `<div class="preview-option"><span class="key">${String.fromCharCode(65 + index)}</span><span>${escapeHtml(option)}</span></div>`,
      )
      .join("");
    return `<div class="preview-options">${options}</div>`;
  }
  return `<div class="preview-answer">
          <input disabled aria-label="${escapeHtml(answer)}" placeholder="${escapeHtml(answer)}">
          <button disabled>${escapeHtml(submit)}</button>
        </div>`;
}

/** The preview block of one task; ``details`` is the parent's part beside the card. */
export function renderTaskPreview(
  task: PanelTaskRow,
  strings: PanelStrings,
  language?: string,
  details = "",
): string {
  const image = taskImage(task.image);
  const card = textFor(language).strings;
  return `<section class="task-preview" aria-label="${escapeHtml(strings.preview)}">
      <p class="muted small">${escapeHtml(strings.previewHint)}</p>
      <div class="preview-body">
      <div class="preview-card">
        ${image ? `<img class="preview-image" src="${escapeHtml(image)}" alt="">` : ""}
        <div class="preview-question">${escapeHtml(task.question || task.id)}</div>
        ${task.solutionHint ? `<div class="preview-solution">${escapeHtml(task.solutionHint)}</div>` : ""}
        ${answerArea(task, card.answer, card.submit)}
        ${task.tip ? `<button class="preview-tip" disabled>💡 ${escapeHtml(card.giveTip)}</button>` : ""}
      </div>
      ${details}
      </div>
    </section>`;
}

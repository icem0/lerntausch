/**
 * The preview of one task in the task table: how the child card shows it.
 *
 * The parent picks a row and sees the task as the child sees it on the
 * dashboard: the picture, the question, the solution hint, the answer field,
 * and the tip button when the task has a tip. The title belongs to the parent
 * only, so it sits above the card and never inside it. Nothing is saved; the
 * preview reads the task as it is stored.
 *
 * Choice tasks show the answer field here: the panel does not carry the
 * options of a task, only the child card does.
 */

import { escapeHtml } from "./card-model";
import { taskImage } from "./child-card/child-view";
import type { PanelTaskRow } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

/** The preview block of the task the parent picked. */
export function renderTaskPreview(task: PanelTaskRow, strings: PanelStrings): string {
  const image = taskImage(task.image);
  const title = task.title
    ? `<div class="preview-parent-title">${escapeHtml(strings.title)}: ${escapeHtml(task.title)}</div>`
    : "";
  return `<section class="task-preview" aria-label="${escapeHtml(strings.preview)}">
      <div class="preview-head">
        <span class="muted small">${escapeHtml(strings.preview)}</span>
        <button class="plain small" data-action="task-preview-close">${escapeHtml(strings.previewClose)}</button>
      </div>
      <p class="muted small">${escapeHtml(strings.previewHint)}</p>
      ${title}
      <div class="preview-card">
        ${image ? `<img class="preview-image" src="${escapeHtml(image)}" alt="">` : ""}
        <div class="preview-question">${escapeHtml(task.question || task.title || task.id)}</div>
        ${task.solutionHint ? `<div class="preview-solution">${escapeHtml(task.solutionHint)}</div>` : ""}
        <div class="preview-answer">
          <input disabled aria-label="${escapeHtml(strings.previewAnswer)}" placeholder="${escapeHtml(strings.previewAnswer)}">
          <button disabled>${escapeHtml(strings.preview)}</button>
        </div>
        ${task.tip ? `<button class="preview-tip" disabled>💡 ${escapeHtml(strings.tip)}</button>` : ""}
      </div>
    </section>`;
}

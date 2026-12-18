/**
 * Markup of the reset page (v0.23.0).
 *
 * Pure functions of the view state (``panel-reset.ts`` keeps the state). The
 * page is not on the tab bar: it is reached by the small link next to the
 * pointer to the settings, so the resets are not under the parent's hand by
 * accident.
 */

import { escapeHtml } from "./card-model";
import { fill, subjectLabel } from "./panel-labels";
import { type ResetState, emptyReset, roundsOf, subjectsOf } from "./panel-reset";
import type { PanelViewState } from "./panel-view";

function esc(value: string): string {
  return escapeHtml(value);
}

/** The page: pick a child, then a subject or the whole child; every reset asks first. */
export function renderResetPage(view: PanelViewState): string {
  const { strings, resolution } = view;
  const state: ResetState = view.reset ?? emptyReset();
  const children = resolution.exercisePage.children;
  const child = children.find((one) => one.id === state.childId);
  const message = state.message ? `<p class="ok" role="status">${esc(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${esc(state.error)}</pre>` : "";
  const options = children
    .map((one) => `<option value="${esc(one.id)}"${one.id === state.childId ? " selected" : ""}>${esc(one.name)}</option>`)
    .join("");
  const picker = children.length
    ? `<label>${esc(strings.resetChild)}
        <select data-reset="child"><option value="">${esc(strings.resetPickChild)}</option>${options}</select></label>`
    : `<p class="muted">${esc(strings.resetNoChildren)}</p>`;
  return `<section class="block">
      <h2>${esc(strings.resetTitle)}</h2>
      <p class="hint">${esc(strings.resetHint)}</p>
      ${message}${error}${picker}
    </section>${child ? renderChild(view, state, child.name) : ""}
    <p><button class="plain" data-action="tab" data-tab="overview">${esc(strings.resetBack)}</button></p>`;
}

function renderChild(view: PanelViewState, state: ResetState, name: string): string {
  return renderSubject(view, state, name) + renderAll(view, state, name);
}

function confirmBox(text: string, strings: PanelViewState["strings"], yes: string, extra: string, ready: boolean, busy: boolean): string {
  return `<div class="confirm" role="alertdialog"><span>${esc(text)}</span>${extra}
      <span class="buttons">
        <button class="danger small" data-action="${yes}"${ready && !busy ? "" : " disabled"}>${esc(strings.resetYes)}</button>
        <button class="plain small" data-action="v-cancel">${esc(strings.resetCancel)}</button>
      </span></div>`;
}

function renderSubject(view: PanelViewState, state: ResetState, name: string): string {
  const { strings, resolution } = view;
  const subjects = subjectsOf(resolution, state.childId);
  const options = subjects
    .map(
      (one) =>
        `<option value="${esc(one)}"${one === state.subject ? " selected" : ""}>${esc(
          subjectLabel(one, view.language, view.labels),
        )}</option>`,
    )
    .join("");
  const body = subjects.length
    ? `<label>${esc(strings.resetSubject)}
        <select data-reset="subject"><option value="">${esc(strings.resetPickSubject)}</option>${options}</select></label>
       <button data-action="v-subject"${state.subject && !state.busy ? "" : " disabled"}>${esc(strings.resetSubjectButton)}</button>`
    : `<p class="muted">${esc(strings.resetNoSubjects)}</p>`;
  const ask =
    state.ask === "subject" && state.subject
      ? confirmBox(
          fill(strings.resetSubjectConfirm, {
            name,
            subject: subjectLabel(state.subject, view.language, view.labels),
            count: roundsOf(resolution, state.childId, state.subject),
          }),
          strings,
          "v-yes",
          "",
          true,
          state.busy,
        )
      : "";
  return `<section class="block">
      <h2>${esc(strings.resetSubjectTitle)}</h2>
      <p class="hint">${esc(strings.resetSubjectText)}</p>${body}${ask}
    </section>`;
}

function renderAll(view: PanelViewState, state: ResetState, name: string): string {
  const { strings } = view;
  const field = `<label>${esc(strings.resetAllTyped)}
      <input type="text" data-reset="typed" value="${esc(state.typed)}" autocomplete="off"></label>`;
  const ask =
    state.ask === "child"
      ? confirmBox(fill(strings.resetAllConfirm, { name }), strings, "v-yes", field, true, state.busy)
      : "";
  return `<section class="block">
      <h2>${esc(strings.resetAllTitle)}</h2>
      <p class="hint">${esc(strings.resetAllText)}</p>
      <button class="danger" data-action="v-child"${state.busy ? " disabled" : ""}>${esc(strings.resetAllButton)}</button>${ask}
    </section>`;
}

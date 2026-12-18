/**
 * The tag management of the task page (December 2026).
 *
 * A table of the tags the parent's own tasks carry, each with its number of
 * tasks and three buttons: **rename**, **merge into another tag** and
 * **delete**. A rename or a merge asks for the new name inline, a delete asks
 * once ("the tag is removed from N tasks"); nothing is written before that.
 * The catalog's own topics are not stored with the tasks and are not listed.
 *
 * Every write is the parent-only command ``lerntausch/manage_tags``; the panel
 * reads the configuration again afterwards. The markup is a pure function of
 * the state, so it is tested without a browser (``panel-tags.test.ts``).
 */

import { errorMessage, escapeHtml } from "./card-model";
import { fill } from "./panel-labels";
import type { PanelHass, PanelTaskRow } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_MANAGE_TAGS = "lerntausch/manage_tags";

export type TagMode = "rename" | "merge" | "delete";

/** One tag and how many tasks carry it. */
export interface TagCount {
  tag: string;
  count: number;
}

/** The tag being changed and what the parent typed so far. */
export interface TagState {
  tag?: string;
  mode?: TagMode;
  target: string;
  busy: boolean;
  message?: string;
  error?: string;
}

export function emptyTags(): TagState {
  return { target: "", busy: false };
}

/** The own tags of the tasks with their counts, most used first. */
export function tagCounts(tasks: PanelTaskRow[]): TagCount[] {
  const counts = new Map<string, number>();
  for (const task of tasks) {
    for (const tag of task.ownTags) counts.set(tag, (counts.get(tag) ?? 0) + 1);
  }
  return [...counts.entries()]
    .map(([tag, count]) => ({ tag, count }))
    .sort((a, b) => b.count - a.count || a.tag.localeCompare(b.tag));
}

/** The message of one change; ``target`` is empty for a delete. */
export function tagMessage(
  entryId: string | undefined,
  mode: TagMode,
  tag: string,
  target: string,
): Record<string, unknown> {
  return {
    type: CMD_MANAGE_TAGS,
    action: mode,
    tags: [tag],
    ...(mode === "delete" ? {} : { target }),
    ...(entryId ? { config_entry_id: entryId } : {}),
  };
}

/** A tag is a word: letters, digits and ``_.-``, at most 40 characters. */
export function validTag(value: string): boolean {
  return /^[\p{L}\p{N}_.-]{1,40}$/u.test(value);
}

function row(item: TagCount, state: TagState, strings: PanelStrings): string {
  const tag = escapeHtml(item.tag);
  const open = state.tag === item.tag && state.mode;
  const buttons = (["rename", "merge", "delete"] as TagMode[])
    .map((mode) => {
      const label = { rename: strings.tagRename, merge: strings.tagMerge, delete: strings.delete }[mode];
      return `<button class="plain small" data-action="t-open" data-mode="${mode}" data-tag="${tag}">${escapeHtml(label)}</button>`;
    })
    .join(" ");
  let form = "";
  if (open === "delete") {
    form = `<div class="confirm" role="alertdialog">${escapeHtml(
      fill(strings.tagDeleteConfirm, { tag: item.tag, count: item.count }),
    )} <button class="danger" data-action="t-apply" data-tag="${tag}"${state.busy ? " disabled" : ""}>${escapeHtml(strings.delete)}</button>
      <button class="plain small" data-action="t-cancel">${escapeHtml(strings.setCancel)}</button></div>`;
  } else if (open) {
    const label = open === "rename" ? strings.tagNewName : strings.tagMergeInto;
    form = `<div class="confirm"><label>${escapeHtml(label)}
        <input type="text" data-tags="target" maxlength="40" value="${escapeHtml(state.target)}"></label>
      <button data-action="t-apply" data-tag="${tag}"${state.busy ? " disabled" : ""}>${escapeHtml(strings.tagApply)}</button>
      <button class="plain small" data-action="t-cancel">${escapeHtml(strings.setCancel)}</button></div>`;
  }
  return `<tr><td><span class="chip">${tag}</span></td><td class="number">${item.count}</td>
    <td>${buttons}${form}</td></tr>`;
}

/** The markup of the tag block. */
export function renderTags(state: TagState, tasks: PanelTaskRow[], strings: PanelStrings): string {
  const counts = tagCounts(tasks);
  const message = state.message ? `<p class="ok" role="status">${escapeHtml(state.message)}</p>` : "";
  const error = state.error ? `<pre class="error" role="alert">${escapeHtml(state.error)}</pre>` : "";
  const body = counts.length
    ? `<div class="scroll"><table><thead><tr><th>${escapeHtml(strings.topics)}</th>
        <th class="number">${escapeHtml(strings.tasks)}</th><th></th></tr></thead>
        <tbody>${counts.map((item) => row(item, state, strings)).join("")}</tbody></table></div>`
    : `<p class="muted">${escapeHtml(strings.noTags)}</p>`;
  return `<h3>${escapeHtml(strings.tagsManage)}</h3>
    <p class="hint">${escapeHtml(strings.tagsHint)}</p>${message}${error}${body}`;
}

/** The state of the tag block and its calls. */
export class TagManager {
  state: TagState = emptyTags();

  constructor(
    private readonly render: () => void,
    private readonly changed: () => void,
  ) {}

  /** The parent typed the new name; nothing renders while typing. */
  setTarget(value: string): void {
    this.state = { ...this.state, target: value.trim() };
  }

  /** A button of the block was pressed (its action starts with ``t-``). */
  action(
    action: string,
    element: HTMLElement,
    hass: PanelHass | undefined,
    entryId: string | undefined,
    strings: PanelStrings,
  ): void {
    if (action === "t-cancel") {
      this.state = { ...this.state, tag: undefined, mode: undefined, target: "", error: undefined };
    } else if (action === "t-open") {
      const mode = element.dataset.mode as TagMode;
      const tag = element.dataset.tag ?? "";
      this.state = { ...this.state, tag, mode, target: "", message: undefined, error: undefined };
    } else if (action === "t-apply" && hass) {
      return void this._apply(hass, entryId, strings);
    }
    this.render();
  }

  private async _apply(hass: PanelHass, entryId: string | undefined, strings: PanelStrings): Promise<void> {
    const { tag, mode, target } = this.state;
    if (!tag || !mode) return;
    if (mode !== "delete" && !validTag(target)) {
      this.state = { ...this.state, error: strings.tagInvalid };
      return this.render();
    }
    this.state = { ...this.state, busy: true, error: undefined };
    this.render();
    try {
      await hass.callWS(tagMessage(entryId, mode, tag, target));
      const text = { rename: strings.tagRenamed, merge: strings.tagMerged, delete: strings.tagDeleted }[mode];
      this.state = { ...emptyTags(), message: fill(text, { tag, target }) };
      this.render();
      this.changed();
      return;
    } catch (error) {
      this.state = { ...this.state, busy: false, error: errorMessage(error) };
    }
    this.render();
  }
}

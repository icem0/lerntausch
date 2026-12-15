/**
 * The task management of the task page: selection, deleting, task sets.
 *
 * The parent ticks tasks in the table (one, a page, or every match of the
 * filters) and then deletes them -- after an inline question, never at once --
 * or adds them to a task set or takes them out of one. The task sets are kept
 * in the block above the table: a new set, its name, its switch, its children.
 *
 * Every write goes through one of the parent-only commands
 * ``lerntausch/delete_tasks``, ``lerntausch/save_task_set`` and
 * ``lerntausch/delete_task_set``; the panel reads the configuration again
 * afterwards. The state is plain data, so the markup (``panel-sets.ts``) is a
 * pure function of it.
 */

import { errorMessage } from "./card-model";
import type { PanelHass, PanelResolution } from "./panel-model";
import { fill } from "./panel-labels";
import type { PanelStrings } from "./panel-strings";
import { type TaskQuery, queryTasks } from "./panel-tasks";

export const CMD_DELETE_TASKS = "lerntausch/delete_tasks";
export const CMD_SAVE_TASK_SET = "lerntausch/save_task_set";
export const CMD_DELETE_TASK_SET = "lerntausch/delete_task_set";

/** The form of a new or a changed task set. */
export interface SetEditor {
  /** The id of the set being changed; absent for a new set. */
  setId?: string;
  name: string;
  enabled: boolean;
  childIds: string[];
}

/** Everything the task management shows. */
export interface ManageState {
  /** The ticked tasks. */
  selected: string[];
  /** The tasks the parent asked to delete: the question is on screen. */
  confirmDelete?: string[];
  /** The task set the parent asked to delete. */
  confirmSet?: string;
  editor?: SetEditor;
  /** The set picked in the bar above the table. */
  bulkSet: string;
  /** The set new tasks of the import and the generator go into ("" = none). */
  target: string;
  busy: boolean;
  /** The block the message and the error belong to. */
  where?: ManageRender;
  message?: string;
  error?: string;
}

export function emptyManage(): ManageState {
  return { selected: [], bulkSet: "", target: "", busy: false };
}

/** What the controller needs from the panel at the moment of an action. */
export interface ManageContext {
  hass?: PanelHass;
  entryId?: string;
  strings: PanelStrings;
  resolution: PanelResolution;
  /** The ids of the tasks on the current page, and of every match. */
  pageIds: string[];
  matchedIds: string[];
}

/** Build the context of an action from what the panel shows. */
export function manageContext(
  view: { strings: PanelStrings; resolution: PanelResolution; taskQuery: TaskQuery },
  hass: PanelHass | undefined,
  entryId: string | undefined,
): ManageContext {
  const child = view.resolution.children.find((one) => one.id === view.taskQuery.child);
  const page = queryTasks(view.resolution.tasks, view.taskQuery, child ? new Set(child.taskIds) : undefined);
  return {
    hass,
    entryId,
    strings: view.strings,
    resolution: view.resolution,
    pageIds: page.groups.reduce((all, group) => all.concat(group.rows.map((row) => row.id)), [] as string[]),
    matchedIds: page.matchedIds,
  };
}

/** The parts of the page a change has to render again. */
export type ManageRender = "results" | "sets";

/** The task management of one panel. */
export class TaskManager {
  state: ManageState = emptyManage();

  constructor(
    private readonly render: (part: ManageRender) => void,
    private readonly changed: () => void,
    private readonly exportSet: (setId: string) => void,
  ) {}

  /** The set id the import and the generator should fill, if any. */
  target(resolution: PanelResolution): string | undefined {
    const id = this.state.target;
    return id && resolution.taskSets.some((set) => set.id === id) ? id : undefined;
  }

  /** Forget ticked tasks that are gone after a read. */
  prune(resolution: PanelResolution): void {
    const known = new Set(resolution.tasks.map((task) => task.id));
    const selected = this.state.selected.filter((id) => known.has(id));
    if (selected.length !== this.state.selected.length) this.state = { ...this.state, selected };
  }

  /** A checkbox, a select or a field of the management changed. */
  input(
    field: string,
    target: HTMLInputElement | HTMLSelectElement,
    ctx: ManageContext,
    type = "change",
  ): void {
    // A text field reports on every key, a checkbox or a select once, on "change".
    if ((field === "editor-name") !== (type === "input")) return;
    const value = String(target.value ?? "");
    const checked = (target as HTMLInputElement).checked === true;
    if (field === "select") {
      const id = target.dataset.task ?? "";
      this._select([id], checked);
      this.render("results");
    } else if (field === "select-page") {
      this._select(ctx.pageIds, checked);
      this.render("results");
    } else if (field === "bulk-set") {
      this.state = { ...this.state, bulkSet: value };
    } else if (field === "target") {
      this.state = { ...this.state, target: value };
    } else if (field === "set-enabled") {
      void this._save(ctx, { set_id: target.dataset.set, enabled: checked }, false);
    } else if (this.state.editor) {
      const editor = { ...this.state.editor };
      if (field === "editor-name") editor.name = value;
      else if (field === "editor-enabled") editor.enabled = checked;
      else if (field === "editor-child") {
        const id = target.dataset.child ?? "";
        editor.childIds = checked
          ? [...editor.childIds.filter((one) => one !== id), id]
          : editor.childIds.filter((one) => one !== id);
      }
      this.state = { ...this.state, editor };
    }
  }

  /** A button of the management was pressed (its action starts with ``m-``). */
  action(action: string, element: HTMLElement, ctx: ManageContext): void {
    const setId = element.dataset.set ?? "";
    const set = ctx.resolution.taskSets.find((one) => one.id === setId);
    if (action === "m-select-matches") this._select(ctx.matchedIds, true);
    else if (action === "m-select-none") this.state = { ...this.state, selected: [] };
    else if (action === "m-delete") {
      const ids = element.dataset.task ? [element.dataset.task] : this.state.selected;
      if (ids.length) this.state = { ...this.state, confirmDelete: ids, message: undefined, error: undefined };
    } else if (action === "m-delete-cancel") this.state = { ...this.state, confirmDelete: undefined };
    else if (action === "m-delete-yes") return void this._delete(ctx);
    else if (action === "m-add" || action === "m-remove") return void this._bulk(ctx, action === "m-add");
    else if (action === "m-set-new") {
      this.state = { ...this.state, editor: { name: "", enabled: true, childIds: [] }, message: undefined };
      return this.render("sets");
    } else if (action === "m-set-edit" && set) {
      this.state = {
        ...this.state,
        editor: { setId: set.id, name: set.name, enabled: set.enabled, childIds: [...set.childIds] },
        message: undefined,
      };
      return this.render("sets");
    } else if (action === "m-set-cancel") {
      this.state = { ...this.state, editor: undefined, confirmSet: undefined };
      return this.render("sets");
    } else if (action === "m-set-save" && this.state.editor) {
      const editor = this.state.editor;
      return void this._save(
        ctx,
        { set_id: editor.setId, name: editor.name, enabled: editor.enabled, child_ids: editor.childIds },
        true,
      );
    } else if (action === "m-set-delete" && set) {
      this.state = { ...this.state, confirmSet: set.id, editor: undefined };
      return this.render("sets");
    } else if (action === "m-set-delete-yes" && set) return void this._deleteSet(ctx, set.id);
    else if (action === "m-set-export" && set) return this.exportSet(set.id);
    else return;
    this.render("results");
  }

  private _select(ids: string[], checked: boolean): void {
    const wanted = new Set(ids.filter((id) => id !== ""));
    const rest = this.state.selected.filter((id) => !wanted.has(id));
    this.state = { ...this.state, selected: checked ? [...rest, ...wanted] : rest };
  }

  private async _call(
    ctx: ManageContext,
    message: Record<string, unknown>,
    part: ManageRender,
  ): Promise<Record<string, unknown> | undefined> {
    if (!ctx.hass) return undefined;
    this.state = { ...this.state, busy: true, where: part, message: undefined, error: undefined };
    this.render(part);
    try {
      const answer = await ctx.hass.callWS<Record<string, unknown>>({
        ...message,
        ...(ctx.entryId ? { config_entry_id: ctx.entryId } : {}),
      });
      this.state = { ...this.state, busy: false };
      return answer ?? {};
    } catch (error) {
      this.state = { ...this.state, busy: false, error: errorMessage(error) };
      this.render(part);
      return undefined;
    }
  }

  private async _delete(ctx: ManageContext): Promise<void> {
    const ids = this.state.confirmDelete ?? [];
    if (!ids.length) return;
    const answer = await this._call(ctx, { type: CMD_DELETE_TASKS, task_ids: ids }, "results");
    if (!answer) return;
    const removed = Array.isArray(answer.rules_removed) ? answer.rules_removed.map(String) : [];
    const gone = new Set(ids);
    const message =
      fill(ctx.strings.deleted, { count: ids.length }) +
      (removed.length ? ` ${fill(ctx.strings.deletedRules, { rules: removed.join(", ") })}` : "");
    this.state = {
      ...this.state,
      confirmDelete: undefined,
      selected: this.state.selected.filter((id) => !gone.has(id)),
      message,
    };
    this.changed();
  }

  private async _bulk(ctx: ManageContext, add: boolean): Promise<void> {
    const set = ctx.resolution.taskSets.find((one) => one.id === this.state.bulkSet);
    const ids = this.state.selected;
    if (!set || !ids.length) return;
    const field = add ? "add_task_ids" : "remove_task_ids";
    const answer = await this._call(ctx, { type: CMD_SAVE_TASK_SET, set_id: set.id, [field]: ids }, "results");
    if (!answer) return;
    const text = add ? ctx.strings.addedToSet : ctx.strings.removedFromSet;
    this.state = { ...this.state, message: fill(text, { count: ids.length, name: set.name }) };
    this.changed();
  }

  private async _save(ctx: ManageContext, fields: Record<string, unknown>, closes: boolean): Promise<void> {
    const message: Record<string, unknown> = { type: CMD_SAVE_TASK_SET };
    for (const [key, value] of Object.entries(fields)) if (value !== undefined) message[key] = value;
    const answer = await this._call(ctx, message, "sets");
    if (!answer) return;
    this.state = {
      ...this.state,
      editor: closes ? undefined : this.state.editor,
      message: fill(ctx.strings.setSaved, { name: String(answer.name ?? fields.name ?? "") }),
    };
    this.changed();
  }

  private async _deleteSet(ctx: ManageContext, setId: string): Promise<void> {
    const answer = await this._call(ctx, { type: CMD_DELETE_TASK_SET, set_id: setId }, "sets");
    if (!answer) return;
    this.state = {
      ...this.state,
      confirmSet: undefined,
      bulkSet: this.state.bulkSet === setId ? "" : this.state.bulkSet,
      target: this.state.target === setId ? "" : this.state.target,
      message: ctx.strings.setDeleted,
    };
    this.changed();
  }
}

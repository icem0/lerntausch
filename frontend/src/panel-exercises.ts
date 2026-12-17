/**
 * The exercises page of the panel (v0.17.0): its state and its writes.
 *
 * The parent makes an exercise on one form: its tasks (a filter or a fixed
 * list), how many are drawn (X) and how many have to be right (Y), the
 * children, the reward, and whether it starts again. The writes go through
 * the parent-only commands ``lerntausch/save_exercise``,
 * ``lerntausch/delete_exercise``, ``lerntausch/preview_exercise`` and
 * ``lerntausch/reset_exercise_run``; the panel reads the configuration again
 * afterwards. The markup lives in ``panel-exercises-view.ts``.
 */

import { errorMessage } from "./card-model";
import { type ExerciseItem, type RepeatMode, isRepeatMode } from "./panel-exercises-model";
import { fill } from "./panel-labels";
import type { PanelHass, PanelResolution } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_SAVE_EXERCISE = "lerntausch/save_exercise";
export const CMD_DELETE_EXERCISE = "lerntausch/delete_exercise";
export const CMD_PREVIEW_EXERCISE = "lerntausch/preview_exercise";
export const CMD_RESET_EXERCISE_RUN = "lerntausch/reset_exercise_run";

/** The form of a new or a changed exercise; numbers stay text while typed. */
export interface ExerciseForm {
  id: string;
  name: string;
  enabled: boolean;
  source: "filter" | "tasks";
  taskIds: string[];
  filterSubject: string;
  filterGrade: string;
  filterTags: string;
  filterSetIds: string[];
  filterLang: string;
  count: string;
  required: string;
  allChildren: boolean;
  childIds: string[];
  reward: string;
  newReward: string;
  repeat: RepeatMode;
  retryMinutes: string;
  requireApproval: boolean;
  periodWeekday: string;
  periodDay: string;
  periodTime: string;
  startDate: string;
  endDate: string;
  /** The set picked to take its tasks over. */
  set: string;
}

/** Everything the exercises page shows besides the document. */
export interface ExerciseState {
  form?: ExerciseForm;
  confirmDelete?: string;
  /** The last count of matching tasks, per child. */
  preview?: Record<string, number>;
  busy: boolean;
  message?: string;
  error?: string;
}

export function emptyExercises(): ExerciseState {
  return { busy: false };
}

/** A fresh form, or the form of a stored exercise. */
export function exerciseForm(item?: ExerciseItem): ExerciseForm {
  return {
    id: item?.id ?? "",
    name: item?.name ?? "",
    enabled: item?.enabled ?? true,
    source: item?.source ?? "filter",
    taskIds: item?.taskIds ?? [],
    filterSubject: item?.filterSubject ?? "",
    filterGrade: item?.filterGrade ?? "",
    filterTags: (item?.filterTags ?? []).join(", "),
    filterSetIds: item?.filterSetIds ?? [],
    filterLang: item?.filterLang ?? "",
    count: String(item?.count ?? 10),
    required: String(item?.required ?? 7),
    allChildren: item?.allChildren ?? true,
    childIds: item?.childIds ?? [],
    reward: item?.reward ?? "",
    newReward: "",
    repeat: item?.repeat ?? "once",
    retryMinutes: String(item?.retryMinutes ?? 0),
    requireApproval: item?.requireApproval ?? false,
    periodWeekday: String(item?.periodWeekday ?? 0),
    periodDay: String(item?.periodDay ?? 1),
    periodTime: item?.periodTime ?? "00:00",
    startDate: item?.startDate ?? "",
    endDate: item?.endDate ?? "",
    set: "",
  };
}

function whole(value: string): number {
  const number = Number.parseInt(value.trim(), 10);
  return Number.isFinite(number) ? number : 0;
}

/** The fields of the form as the commands take them. */
export function exerciseFields(form: ExerciseForm): Record<string, unknown> {
  const grade = form.filterGrade.trim();
  return {
    name: form.name.trim(),
    enabled: form.enabled,
    source: form.source,
    task_ids: form.source === "tasks" ? form.taskIds : [],
    filter_subject: form.filterSubject,
    filter_grade: grade === "" ? null : whole(grade),
    filter_tags: form.filterTags.split(",").map((one) => one.trim()).filter((one) => one !== ""),
    filter_set_ids: form.filterSetIds,
    filter_lang: form.filterLang,
    count: whole(form.count),
    required: whole(form.required),
    all_children: form.allChildren,
    child_ids: form.allChildren ? [] : form.childIds,
    reward: form.newReward.trim() || form.reward,
    repeat: form.repeat,
    retry_minutes: whole(form.retryMinutes),
    require_approval: form.requireApproval,
    period_weekday: whole(form.periodWeekday),
    period_day: whole(form.periodDay) || 1,
    period_time: form.periodTime.trim() || "00:00",
    start_date: form.startDate,
    end_date: form.endDate,
  };
}

/** What an action needs from the panel at its moment. */
export interface ExerciseContext {
  hass?: PanelHass;
  entryId?: string;
  strings: PanelStrings;
  resolution: PanelResolution;
}

/** The fields that change the state while typed, without a render. */
const TYPED = ["name", "filterGrade", "filterTags", "count", "required", "newReward", "retryMinutes", "periodDay", "periodTime"];

/** The exercises page of one panel. */
export class ExerciseEditor {
  state: ExerciseState = emptyExercises();

  constructor(
    private readonly render: () => void,
    private readonly changed: () => void,
  ) {}

  private set(patch: Partial<ExerciseState>): void {
    this.state = { ...this.state, ...patch };
    this.render();
  }

  private patchForm(patch: Partial<ExerciseForm>, render = true): void {
    const form = this.state.form;
    if (!form) return;
    if (render) this.set({ form: { ...form, ...patch } });
    else this.state = { ...this.state, form: { ...form, ...patch } };
  }

  /** A button of the page. */
  action(action: string, element: HTMLElement, ctx: ExerciseContext): void {
    const id = element.dataset.exerciseId ?? "";
    const fresh = { message: undefined, error: undefined, preview: undefined };
    if (action === "x-new") this.set({ form: exerciseForm(), ...fresh });
    else if (action === "x-edit") {
      const item = ctx.resolution.exercisePage.items.find((one) => one.id === id);
      if (item) this.set({ form: exerciseForm(item), ...fresh });
    } else if (action === "x-cancel") this.set({ form: undefined, confirmDelete: undefined, preview: undefined });
    else if (action === "x-take-set") this.takeSet(ctx);
    else if (action === "x-clear") this.patchForm({ taskIds: [] });
    else if (action === "x-save") void this.save(ctx);
    else if (action === "x-preview") void this.preview(ctx);
    else if (action === "x-delete") this.set({ confirmDelete: id });
    else if (action === "x-delete-yes") void this.remove(ctx, id);
    else if (action === "x-reset") void this.reset(ctx, id, element.dataset.child ?? "");
  }

  /** A field of the page changed; ``typing`` is an input event of a text field. */
  input(field: string, target: HTMLInputElement | HTMLSelectElement, typing: boolean): void {
    const value = String(target.value ?? "");
    const checked = (target as HTMLInputElement).checked === true;
    const form = this.state.form;
    if (!form) return;
    if (TYPED.includes(field)) {
      if (typing) this.patchForm({ [field]: value } as Partial<ExerciseForm>, false);
      return;
    }
    if (typing) return;
    if (field === "task") this.patchForm({ taskIds: toggle(form.taskIds, target.dataset.task, checked) });
    else if (field === "filterSet") this.patchForm({ filterSetIds: toggle(form.filterSetIds, target.dataset.set, checked) });
    else if (field === "child") this.patchForm({ childIds: toggle(form.childIds, target.dataset.child, checked) });
    else if (field === "allChildren") this.patchForm({ allChildren: checked });
    else if (field === "enabled") this.patchForm({ enabled: checked });
    else if (field === "approval") this.patchForm({ requireApproval: value === "yes" });
    else if (field === "source") this.patchForm({ source: value === "tasks" ? "tasks" : "filter", set: "" });
    else if (field === "repeat") this.patchForm({ repeat: isRepeatMode(value) ? value : "once" });
    else if (["filterSubject", "filterLang", "reward", "set", "periodWeekday", "startDate", "endDate"].includes(field)) {
      this.patchForm({ [field]: value } as Partial<ExerciseForm>);
    }
  }

  private takeSet(ctx: ExerciseContext): void {
    const form = this.state.form;
    const set = ctx.resolution.taskSets.find((one) => one.id === form?.set);
    if (!form || !set) return;
    this.patchForm({ taskIds: [...new Set([...form.taskIds, ...set.taskIds])] });
  }

  private async call<T>(ctx: ExerciseContext, message: Record<string, unknown>): Promise<T | undefined> {
    if (!ctx.hass) return undefined;
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: undefined, error: undefined });
    try {
      return (await ctx.hass.callWS<T>(message)) ?? ({} as T);
    } catch (error) {
      this.set({ error: errorMessage(error) });
      return undefined;
    } finally {
      this.state = { ...this.state, busy: false };
    }
  }

  /** The refusal of an incomplete form, in words; empty when it is complete. */
  private check(form: ExerciseForm, strings: PanelStrings): string {
    if (!form.name.trim()) return strings.exNeedName;
    if (form.source === "tasks" && !form.taskIds.length) return strings.exNeedTasks;
    if (!form.allChildren && !form.childIds.length) return strings.exNeedChild;
    return "";
  }

  private async save(ctx: ExerciseContext): Promise<void> {
    const form = this.state.form;
    if (!form) return;
    const refusal = this.check(form, ctx.strings);
    if (refusal) return this.set({ error: refusal });
    const message: Record<string, unknown> = { type: CMD_SAVE_EXERCISE, ...exerciseFields(form) };
    if (form.id) message.exercise_id = form.id;
    if (await this.call(ctx, message)) {
      this.set({ form: undefined, preview: undefined, message: fill(ctx.strings.exSaved, { name: form.name.trim() }) });
      this.changed();
    }
  }

  private async preview(ctx: ExerciseContext): Promise<void> {
    const form = this.state.form;
    if (!form) return;
    const fields = exerciseFields(form);
    delete fields.name;
    const answer = await this.call<{ children?: Record<string, number> }>(ctx, {
      type: CMD_PREVIEW_EXERCISE,
      ...fields,
    });
    if (answer) this.set({ preview: answer.children ?? {} });
  }

  private async remove(ctx: ExerciseContext, id: string): Promise<void> {
    if (await this.call(ctx, { type: CMD_DELETE_EXERCISE, exercise_id: id })) {
      this.set({ confirmDelete: undefined, form: undefined, message: ctx.strings.exDeleted });
      this.changed();
    }
  }

  private async reset(ctx: ExerciseContext, id: string, childId: string): Promise<void> {
    const child = ctx.resolution.exercisePage.children.find((one) => one.id === childId);
    if (await this.call(ctx, { type: CMD_RESET_EXERCISE_RUN, exercise_id: id, child_id: childId })) {
      this.set({ message: fill(ctx.strings.exResetDone, { name: child?.name ?? childId }) });
      this.changed();
    }
  }
}

function toggle(values: string[], value: string | undefined, on: boolean): string[] {
  if (!value) return values;
  const rest = values.filter((one) => one !== value);
  return on ? [...rest, value] : rest;
}

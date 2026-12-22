/**
 * The exercises page of the panel (v0.17.0, v0.20.0): its state and its writes.
 *
 * The parent makes an exercise on one form: its tasks (every match of the
 * filters or single ticked ones, ``panel-exercise-pick.ts``), how many are drawn (X), whether it starts again and whether a parent
 * confirms each answer. **Who** gets it, **when**, **what for** and **which
 * grade passes** live on the assignment (:mod:`./panel-assignments`).
 *
 * The writes go through the parent-only commands ``lerntausch/save_exercise``,
 * ``lerntausch/delete_exercise`` and
 * ``lerntausch/reset_exercise_run``; the panel reads the configuration again
 * afterwards. The markup lives in ``panel-exercises-view.ts``.
 */

import { errorMessage } from "./card-model";
import { type ExerciseItem, type RepeatMode, isRepeatMode } from "./panel-exercises-model";
import { PICK_STEP, pickMatches, pickable } from "./panel-exercise-pick";
import { fill } from "./panel-labels";
import type { PanelHass, PanelResolution } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_SAVE_EXERCISE = "lerntausch/save_exercise";
export const CMD_DELETE_EXERCISE = "lerntausch/delete_exercise";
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
  filterSchoolType: string;
  filterTags: string[];
  filterSetIds: string[];
  filterLang: string;
  count: string;
  repeat: RepeatMode;
  retryMinutes: string;
  requireApproval: boolean;
  periodWeekday: string;
  periodDay: string;
  periodTime: string;
  /** The words the list of tasks to tick is searched for; not stored. */
  search: string;
  /** Show the ticked tasks only. */
  onlyChosen: boolean;
  /** How many tasks the list shows. */
  shown: number;
}

/** Everything the exercises page shows besides the document. */
export interface ExerciseState {
  form?: ExerciseForm;
  confirmDelete?: string;
  /** The restart of a run waits for the parent's yes. */
  confirmReset?: { exerciseId: string; childId: string };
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
    filterSchoolType: item?.filterSchoolType ?? "",
    filterTags: item?.filterTags ?? [],
    filterSetIds: item?.filterSetIds ?? [],
    filterLang: item?.filterLang ?? "",
    count: String(item?.count ?? 10),
    repeat: item?.repeat ?? "once",
    retryMinutes: String(item?.retryMinutes ?? 0),
    requireApproval: item?.requireApproval ?? false,
    periodWeekday: String(item?.periodWeekday ?? 0),
    periodDay: String(item?.periodDay ?? 1),
    periodTime: item?.periodTime ?? "00:00",
    search: "",
    onlyChosen: false,
    shown: PICK_STEP,
  };
}

function whole(value: string): number {
  const number = Number.parseInt(value.trim(), 10);
  return Number.isFinite(number) ? number : 0;
}

/** The fields of the form as the commands take them. */
export function exerciseFields(form: ExerciseForm): Record<string, unknown> {
  // With ticked tasks the filters only helped to find them: stored, they would
  // name the wrong subject for the grade of a round.
  const filter = form.source === "filter";
  const grade = filter ? form.filterGrade.trim() : "";
  return {
    name: form.name.trim(),
    enabled: form.enabled,
    source: form.source,
    task_ids: form.source === "tasks" ? form.taskIds : [],
    filter_subject: filter ? form.filterSubject : "",
    filter_grade: grade === "" ? null : whole(grade),
    filter_school_type: filter ? form.filterSchoolType.trim() : "",
    filter_tags: filter ? form.filterTags.filter((one) => one !== "") : [],
    filter_set_ids: filter ? form.filterSetIds : [],
    filter_lang: filter ? form.filterLang : "",
    count: whole(form.count),
    repeat: form.repeat,
    retry_minutes: whole(form.retryMinutes),
    require_approval: form.requireApproval,
    period_weekday: whole(form.periodWeekday),
    period_day: whole(form.periodDay) || 1,
    period_time: form.periodTime.trim() || "00:00",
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
const TYPED = ["name", "count", "search", "retryMinutes", "periodDay", "periodTime"];

/** What of the picker has to render again: the head, the list and the summary, or all but the list. */
export type PickRender = "all" | "sums";

/** The exercises page of one panel. */
export class ExerciseEditor {
  state: ExerciseState = emptyExercises();

  constructor(
    private readonly render: () => void,
    private readonly changed: () => void,
    /** Render parts of the picker only: the list keeps its place, a field its caret. */
    private readonly renderPick: (part: PickRender) => void = () => render(),
    /** An exercise was saved to be assigned at once. */
    private readonly assign: (exerciseId: string) => void = () => undefined,
  ) {}

  /** Open the form with tasks chosen elsewhere (the task page, a task set). */
  start(patch: Partial<ExerciseForm>): void {
    this.state = { busy: false, form: { ...exerciseForm(), ...patch } };
    this.render();
  }

  /** Change the choice of tasks and render the picker only. */
  private pick(patch: Partial<ExerciseForm>, part: PickRender = "all"): void {
    this.patchForm(patch, false);
    this.renderPick(part);
  }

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
    const fresh = { message: undefined, error: undefined };
    if (action === "x-new") this.set({ form: exerciseForm(), ...fresh });
    else if (action === "x-edit") {
      const item = ctx.resolution.exercisePage.items.find((one) => one.id === id);
      if (item) this.set({ form: exerciseForm(item), ...fresh });
    } else if (action === "x-cancel") {
      this.set({ form: undefined, confirmDelete: undefined, confirmReset: undefined });
    } else if (action === "x-source") {
      const source = element.dataset.source === "tasks" ? "tasks" : "filter";
      this.patchForm({ source, search: "", onlyChosen: false, shown: PICK_STEP });
    } else if (action === "x-drop-tag" || action === "x-drop-set") {
      const key = action === "x-drop-tag" ? "filterTags" : "filterSetIds";
      const rest = (this.state.form?.[key] ?? []).filter((one) => one !== element.dataset.value);
      this.patchForm({ [key]: rest, shown: PICK_STEP } as Partial<ExerciseForm>);
    } else if (action === "x-clear") this.pick({ taskIds: [], onlyChosen: false });
    else if (action === "x-more") this.pick({ shown: (this.state.form?.shown ?? 0) + PICK_STEP });
    else if (action === "x-save") void this.save(ctx);
    else if (action === "x-save-assign") void this.save(ctx, true);
    else if (action === "x-delete") this.set({ confirmDelete: id });
    else if (action === "x-delete-yes") void this.remove(ctx, id);
    else if (action === "x-reset") this.set({ confirmReset: { exerciseId: id, childId: element.dataset.child ?? "" } });
    else if (action === "x-reset-no") this.set({ confirmReset: undefined });
    else if (action === "x-reset-yes") void this.reset(ctx, id, element.dataset.child ?? "");
  }

  /** A field of the page changed; ``typing`` is an input event of a text field. */
  input(field: string, target: HTMLInputElement | HTMLSelectElement, typing: boolean, ctx?: ExerciseContext): void {
    const value = String(target.value ?? "");
    const checked = (target as HTMLInputElement).checked === true;
    const form = this.state.form;
    if (!form) return;
    if (TYPED.includes(field)) {
      if (!typing) return;
      this.patchForm({ [field]: value } as Partial<ExerciseForm>, false);
      if (field === "search") this.pick({ shown: PICK_STEP, onlyChosen: false });
      else if (field === "count") this.renderPick("sums");
      return;
    }
    if (typing) return;
    if (field === "task") this.pick({ taskIds: toggle(form.taskIds, target.dataset.task, checked) }, "sums");
    else if (field === "onlyChosen") this.pick({ onlyChosen: checked, shown: PICK_STEP });
    else if (field === "all") this.tickMatches(form, checked, ctx);
    else if (field === "addSet") this.patchForm({ filterSetIds: toggle(form.filterSetIds, value, true), shown: PICK_STEP });
    else if (field === "addTag") this.patchForm({ filterTags: toggle(form.filterTags, value, true), shown: PICK_STEP });
    else if (field === "enabled") this.patchForm({ enabled: checked });
    else if (field === "approval") this.patchForm({ requireApproval: value === "yes" });
    else if (field === "repeat") this.patchForm({ repeat: isRepeatMode(value) ? value : "once" });
    else if (["filterSubject", "filterLang", "filterGrade", "filterSchoolType", "periodWeekday"].includes(field)) {
      this.patchForm({ [field]: value, shown: PICK_STEP } as Partial<ExerciseForm>);
    }
  }

  /** Tick or untick every task that matches the filters and the search. */
  private tickMatches(form: ExerciseForm, on: boolean, ctx?: ExerciseContext): void {
    const ids = pickMatches(ctx?.resolution.tasks ?? [], form).map((task) => task.id);
    const rest = form.taskIds.filter((id) => !ids.includes(id));
    this.pick({ taskIds: on ? [...rest, ...ids] : rest });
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
    return "";
  }

  private async save(ctx: ExerciseContext, assign = false): Promise<void> {
    const form = this.state.form;
    if (!form) return;
    const refusal = this.check(form, ctx.strings);
    if (refusal) return this.set({ error: refusal });
    const message: Record<string, unknown> = { type: CMD_SAVE_EXERCISE, ...exerciseFields(form) };
    if (form.id) message.exercise_id = form.id;
    const saved = await this.call<{ exercise_id?: string }>(ctx, message);
    if (saved) {
      this.set({ form: undefined, message: fill(ctx.strings.exSaved, { name: form.name.trim() }) });
      this.changed();
      if (assign && saved.exercise_id) this.assign(saved.exercise_id);
    }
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
      this.set({ confirmReset: undefined, message: fill(ctx.strings.exResetDone, { name: child?.name ?? childId }) });
      this.changed();
    }
  }
}

function toggle(values: string[], value: string | undefined, on: boolean): string[] {
  if (!value) return values;
  const rest = values.filter((one) => one !== value);
  return on ? [...rest, value] : rest;
}

/** The form of an exercise from tasks ticked on the task page. */
export function formOfTasks(taskIds: string[], resolution: PanelResolution): Partial<ExerciseForm> {
  const known = new Set(pickable(resolution.tasks).map((task) => task.id));
  const chosen = taskIds.filter((id) => known.has(id));
  const count = String(Math.min(10, Math.max(1, chosen.length)));
  return { source: "tasks", taskIds: chosen, count, onlyChosen: true };
}

/** The form of an exercise from a task set: its tasks, also the ones added later. */
export function formOfSet(setId: string, resolution: PanelResolution): Partial<ExerciseForm> {
  const set = resolution.taskSets.find((one) => one.id === setId);
  if (!set) return {};
  const count = String(Math.min(10, Math.max(1, set.taskIds.length)));
  return { source: "filter", filterSetIds: [set.id], name: set.name, count };
}

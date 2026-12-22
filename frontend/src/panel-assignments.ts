/**
 * The assignments page of the panel (v0.20.0): its state and its writes.
 *
 * A parent makes an assignment on one form: the exercise, the child, the
 * reward, the pass grade and the date window. The writes go through the
 * parent-only commands ``lerntausch/save_assignment`` and
 * ``lerntausch/delete_assignment``; the panel reads the configuration again
 * afterwards. The markup lives in ``panel-assignments-view.ts``.
 */

import { errorMessage } from "./card-model";
import { type AssignmentItem } from "./panel-assignments-model";
import type { PanelHass, PanelResolution } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_SAVE_ASSIGNMENT = "lerntausch/save_assignment";
export const CMD_DELETE_ASSIGNMENT = "lerntausch/delete_assignment";

/** The form of a new or a changed assignment; numbers stay text while typed. */
export interface AssignmentForm {
  id: string;
  exerciseId: string;
  childId: string;
  reward: string;
  newReward: string;
  passGrade: string;
  startDate: string;
  endDate: string;
  enabled: boolean;
}

/** Everything the assignments page shows besides the document. */
export interface AssignmentState {
  form?: AssignmentForm;
  confirmDelete?: string;
  busy: boolean;
  message?: string;
  error?: string;
}

export function emptyAssignments(): AssignmentState {
  return { busy: false };
}

/** A fresh form, or the form of a stored assignment. */
export function assignmentForm(item?: AssignmentItem): AssignmentForm {
  return {
    id: item?.id ?? "",
    exerciseId: item?.exerciseId ?? "",
    childId: item?.childId ?? "",
    reward: item?.reward ?? "",
    newReward: "",
    passGrade: String(item?.passGrade ?? 3),
    startDate: item?.startDate ?? "",
    endDate: item?.endDate ?? "",
    enabled: item?.enabled ?? true,
  };
}

function whole(value: string): number {
  const number = Number.parseInt(value.trim(), 10);
  return Number.isFinite(number) ? number : 0;
}

/** The fields of the form as the commands take them. */
export function assignmentFields(form: AssignmentForm): Record<string, unknown> {
  return {
    exercise_id: form.exerciseId,
    child_id: form.childId,
    reward: form.newReward.trim() || form.reward,
    pass_grade: whole(form.passGrade),
    start_date: form.startDate,
    end_date: form.endDate,
    enabled: form.enabled,
  };
}

/** What an action needs from the panel at its moment. */
export interface AssignmentContext {
  hass?: PanelHass;
  entryId?: string;
  strings: PanelStrings;
  resolution: PanelResolution;
}

/** The fields that change the state while typed, without a render. */
const TYPED = ["newReward", "passGrade"];

/** The assignments page of one panel. */
export class AssignmentEditor {
  state: AssignmentState = emptyAssignments();

  constructor(
    private readonly render: () => void,
    private readonly changed: () => void,
  ) {}

  /** Open the form for an exercise that was just saved. */
  start(exerciseId: string): void {
    this.state = { busy: false, form: { ...assignmentForm(), exerciseId } };
    this.render();
  }

  private set(patch: Partial<AssignmentState>): void {
    this.state = { ...this.state, ...patch };
    this.render();
  }

  private patchForm(patch: Partial<AssignmentForm>, render = true): void {
    const form = this.state.form;
    if (!form) return;
    if (render) this.set({ form: { ...form, ...patch } });
    else this.state = { ...this.state, form: { ...form, ...patch } };
  }

  /** A button of the page. */
  action(action: string, element: HTMLElement, ctx: AssignmentContext): void {
    const id = element.dataset.assignmentId ?? "";
    const fresh = { message: undefined, error: undefined };
    if (action === "z-new") this.set({ form: assignmentForm(), ...fresh });
    else if (action === "z-edit") {
      const item = ctx.resolution.assignmentPage.items.find((one) => one.id === id);
      if (item) this.set({ form: assignmentForm(item), ...fresh });
    } else if (action === "z-cancel") this.set({ form: undefined, confirmDelete: undefined });
    else if (action === "z-save") void this.save(ctx);
    else if (action === "z-delete") this.set({ confirmDelete: id });
    else if (action === "z-delete-yes") void this.remove(ctx, id);
  }

  /** A field of the page changed; ``typing`` is an input event of a text field. */
  input(field: string, target: HTMLInputElement | HTMLSelectElement, typing: boolean): void {
    const value = String(target.value ?? "");
    const checked = (target as HTMLInputElement).checked === true;
    const form = this.state.form;
    if (!form) return;
    if (TYPED.includes(field)) {
      this.patchForm({ [field]: value } as Partial<AssignmentForm>, !typing);
      return;
    }
    if (typing) return;
    if (field === "enabled") this.patchForm({ enabled: checked });
    else if (["exerciseId", "childId", "reward", "passGrade", "startDate", "endDate"].includes(field)) {
      this.patchForm({ [field]: value } as Partial<AssignmentForm>);
    }
  }

  private async call<T>(ctx: AssignmentContext, message: Record<string, unknown>): Promise<T | undefined> {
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
  private check(form: AssignmentForm, strings: PanelStrings): string {
    if (!form.exerciseId) return strings.asNeedExercise;
    if (!form.childId) return strings.asNeedChild;
    return "";
  }

  private async save(ctx: AssignmentContext): Promise<void> {
    const form = this.state.form;
    if (!form) return;
    const refusal = this.check(form, ctx.strings);
    if (refusal) return this.set({ error: refusal });
    const message: Record<string, unknown> = {
      type: CMD_SAVE_ASSIGNMENT,
      ...assignmentFields(form),
    };
    if (form.id) message.assignment_id = form.id;
    if (await this.call(ctx, message)) {
      const name =
        ctx.resolution.assignmentPage.exercises.find((one) => one.id === form.exerciseId)?.name ??
        form.exerciseId;
      this.set({ form: undefined, message: ctx.strings.asSaved.replace("%name%", name) });
      this.changed();
    }
  }

  private async remove(ctx: AssignmentContext, id: string): Promise<void> {
    if (await this.call(ctx, { type: CMD_DELETE_ASSIGNMENT, assignment_id: id })) {
      this.set({ confirmDelete: undefined, form: undefined, message: ctx.strings.asDeleted });
      this.changed();
    }
  }
}

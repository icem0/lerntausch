/**
 * The reset page of the panel (v0.23.0): its state and its writes.
 *
 * A parent takes values of one child away so it starts fresh: the grade of one
 * subject or everything the child collected. Both go through the parent-only
 * command ``lerntausch/reset_values`` and both ask first; the reset of a whole
 * child asks for the child's name, so a stray click cannot trigger it. The
 * panel reads the configuration again afterwards. The markup lives in
 * ``panel-reset-view.ts``; restarting one exercise run is on the exercises page.
 */

import { errorMessage } from "./card-model";
import { fill, subjectLabel } from "./panel-labels";
import type { PanelHass, PanelResolution } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_RESET_VALUES = "lerntausch/reset_values";

/** What is about to be reset, waiting for the parent's yes. */
export type ResetAsk = "subject" | "child";

/** Everything the reset page shows besides the document. */
export interface ResetState {
  childId: string;
  subject: string;
  ask?: ResetAsk;
  /** What the parent typed to confirm the reset of a whole child. */
  typed: string;
  busy: boolean;
  message?: string;
  error?: string;
}

export function emptyReset(): ResetState {
  return { childId: "", subject: "", typed: "", busy: false };
}

/** What an action needs from the panel at its moment. */
export interface ResetContext {
  hass?: PanelHass;
  entryId?: string;
  strings: PanelStrings;
  resolution: PanelResolution;
  language?: string;
}

/** The subjects a child has rounds in, sorted. */
export function subjectsOf(resolution: PanelResolution, childId: string): string[] {
  const child = resolution.exercisePage.children.find((one) => one.id === childId);
  return [...new Set((child?.runs ?? []).map((run) => run.subject ?? "").filter((one) => one !== ""))].sort();
}

/** How many rounds a subject has for the child. */
export function roundsOf(resolution: PanelResolution, childId: string, subject: string): number {
  const child = resolution.exercisePage.children.find((one) => one.id === childId);
  return (child?.runs ?? []).filter((run) => run.subject === subject).length;
}

/** Zero-width and other invisible format characters that survive ``String.trim``. */
const INVISIBLE_CHARS = /[\u200B\u200C\u200D\u200E\u200F]/g;

/** Whether the typed text names the child (case, outer spaces and invisible format characters do not matter). */
export function namesChild(typed: string, name: string): boolean {
  const clean = (value: string) => value.replace(INVISIBLE_CHARS, "").trim();
  return clean(typed).toLocaleLowerCase() === clean(name).toLocaleLowerCase() && clean(name) !== "";
}

/** The reset page of one panel. */
export class ResetEditor {
  state: ResetState = emptyReset();

  constructor(
    private readonly render: () => void,
    private readonly changed: () => void,
  ) {}

  private set(patch: Partial<ResetState>): void {
    this.state = { ...this.state, ...patch };
    this.render();
  }

  /** Leave the page: a question left open is dropped. */
  leave(): void {
    this.state = { ...emptyReset(), childId: this.state.childId };
  }

  /** A button of the page. */
  action(action: string, ctx: ResetContext): void {
    if (action === "v-subject") this.set({ ask: "subject", typed: "", message: undefined, error: undefined });
    else if (action === "v-child") this.set({ ask: "child", typed: "", message: undefined, error: undefined });
    else if (action === "v-cancel") this.set({ ask: undefined, typed: "" });
    else if (action === "v-yes") void this.confirm(ctx);
  }

  /** A field of the page changed; ``typing`` is an input event of a text field. */
  input(field: string, target: HTMLInputElement | HTMLSelectElement, typing: boolean): void {
    const value = String(target.value ?? "");
    // The name is typed without a render, so the field keeps its focus; the
    // yes button checks it when it is pressed.
    if (field === "typed") {
      this.state = { ...this.state, typed: value };
      return;
    }
    if (typing) return;
    if (field === "child") this.set({ childId: value, subject: "", ask: undefined, typed: "" });
    else if (field === "subject") this.set({ subject: value, ask: undefined });
  }

  private async confirm(ctx: ResetContext): Promise<void> {
    const { childId, subject, ask, typed } = this.state;
    const child = ctx.resolution.exercisePage.children.find((one) => one.id === childId);
    if (!ctx.hass || !child || this.state.busy) return;
    if (ask === "child" && !namesChild(typed, child.name)) {
      return this.set({ error: fill(ctx.strings.resetAllMismatch, { name: child.name }) });
    }
    if (ask === "subject" && !subject) return;
    const message: Record<string, unknown> =
      ask === "subject"
        ? { type: CMD_RESET_VALUES, scope: "subject", child_id: childId, subject }
        : { type: CMD_RESET_VALUES, scope: "child", child_id: childId };
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: undefined, error: undefined });
    try {
      const answer = await ctx.hass.callWS<{ removed?: number }>(message);
      const values = { name: child.name, count: answer?.removed ?? 0, subject: subjectLabel(subject, ctx.language) };
      const done = ask === "subject" ? ctx.strings.resetSubjectDone : ctx.strings.resetAllDone;
      this.state = { ...this.state, busy: false, ask: undefined, typed: "", subject: "" };
      this.set({ message: fill(done, values) });
      this.changed();
    } catch (error) {
      this.set({ busy: false, error: errorMessage(error) });
    }
  }
}

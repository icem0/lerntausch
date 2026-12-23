/**
 * The children and parents pages of the panel (v1.4.0): their form and writes.
 *
 * Both pages have the same shape -- a list, a button that adds, a button per
 * row that changes -- so one editor serves both. It writes through the
 * admin-only commands ``lerntausch/save_child`` and ``lerntausch/save_parent``;
 * the panel reads the configuration again afterwards. The markup lives in
 * ``panel-people-view.ts``.
 */

import { errorMessage } from "./card-model";
import type { PanelHass, PanelResolution } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_SAVE_CHILD = "lerntausch/save_child";
export const CMD_SAVE_PARENT = "lerntausch/save_parent";

/** The form of a new or a changed child or parent; numbers stay text while typed. */
export interface PersonForm {
  id: string;
  account: string;
  grade: string;
  birthYear: string;
  schoolType: string;
  notify: string;
  ownView: boolean;
}

/** Everything one of the two pages shows besides the document. */
export interface PeopleState {
  form?: PersonForm;
  busy: boolean;
  message?: string;
  error?: string;
}

/** What an action needs from the panel at its moment. */
export interface PeopleContext {
  hass?: PanelHass;
  entryId?: string;
  strings: PanelStrings;
  resolution: PanelResolution;
}

const EMPTY: PersonForm = {
  id: "", account: "", grade: "", birthYear: "", schoolType: "", notify: "", ownView: true,
};

/** The form of a stored child. */
export function childForm(id: string, resolution: PanelResolution): PersonForm | undefined {
  const child = resolution.children.find((one) => one.id === id);
  return child && {
    ...EMPTY,
    id,
    account: child.account,
    grade: String(child.grade ?? ""),
    birthYear: String(child.birthYear ?? ""),
    schoolType: child.schoolType ?? "",
    notify: resolution.people?.childNotify[id] ?? "",
  };
}

/** The form of a stored parent. */
export function parentForm(id: string, resolution: PanelResolution): PersonForm | undefined {
  const parent = resolution.parents.find((one) => one.id === id);
  return parent && {
    ...EMPTY,
    id,
    account: parent.account,
    notify: parent.notify.replace(/^notify\./, ""),
    ownView: parent.ownView,
  };
}

/** The sentence of the panel for a refusal ``"<key>: <detail>"`` of the backend. */
export function refusalText(message: string, strings: PanelStrings): string {
  const known: Record<string, string> = {
    invalid_account: strings.pplNeedAccount,
    class_required: strings.pplNeedClass,
    invalid_birth_year: strings.pplBadYear,
    class_out_of_range: strings.pplBadYear,
    child_is_parent: strings.pplChildIsParent,
    parent_is_child: strings.pplParentIsChild,
    already_enrolled: strings.pplChildExists,
    already_configured: strings.pplParentExists,
    notify_target_taken: strings.pplNotifyTaken,
  };
  return known[message.split(":", 1)[0]] ?? message;
}

/** One of the two pages of one panel. */
export class PeopleEditor {
  state: PeopleState = { busy: false };

  constructor(
    private readonly kind: "child" | "parent",
    private readonly render: () => void,
    private readonly changed: () => void,
  ) {}

  private set(patch: Partial<PeopleState>): void {
    this.state = { ...this.state, ...patch };
    this.render();
  }

  /** A button of the page: ``new``, ``edit``, ``cancel`` or ``save``. */
  action(action: string, element: HTMLElement, ctx: PeopleContext): void {
    const fresh = { message: undefined, error: undefined };
    if (action === "new") this.set({ form: { ...EMPTY }, ...fresh });
    else if (action === "edit") {
      const read = this.kind === "child" ? childForm : parentForm;
      this.set({ form: read(element.dataset.person ?? "", ctx.resolution), ...fresh });
    } else if (action === "cancel") this.set({ form: undefined, ...fresh });
    else if (action === "save") void this.save(ctx);
  }

  /** A field of the form changed; ``typing`` is an input event of a text field. */
  input(field: string, target: HTMLInputElement | HTMLSelectElement, typing: boolean): void {
    const form = this.state.form;
    if (!form || !(field in EMPTY) || field === "id") return;
    const value = field === "ownView" ? (target as HTMLInputElement).checked : String(target.value ?? "");
    const state = { ...this.state, form: { ...form, [field]: value } };
    // A text field keeps its caret: its value is taken over without a render.
    if (typing) this.state = state;
    else this.set(state);
  }

  /** The refusal of an incomplete form, in words; empty when it is complete. */
  private check(form: PersonForm, strings: PanelStrings): string {
    if (!form.account) return strings.pplNeedAccount;
    if (this.kind === "parent") return "";
    const year = form.birthYear.trim();
    if (year && !/^\d{4}$/.test(year)) return strings.pplBadYear;
    return form.grade || year ? "" : strings.pplNeedClass;
  }

  private message(form: PersonForm): Record<string, unknown> {
    const shared = { ha_user_id: form.account, notify_service: form.notify || null };
    if (this.kind === "parent") {
      return {
        type: CMD_SAVE_PARENT,
        ...(form.id ? { parent_id: form.id } : {}),
        ...shared,
        own_view: form.ownView,
      };
    }
    return {
      type: CMD_SAVE_CHILD,
      ...(form.id ? { child_id: form.id } : {}),
      ...shared,
      grade: form.grade ? Number(form.grade) : null,
      birth_year: form.birthYear.trim() ? Number(form.birthYear.trim()) : null,
      school_type: form.schoolType || null,
    };
  }

  private async save(ctx: PeopleContext): Promise<void> {
    const form = this.state.form;
    if (!form || !ctx.hass || this.state.busy) return;
    const refusal = this.check(form, ctx.strings);
    if (refusal) return this.set({ error: refusal, message: undefined });
    const message = this.message(form);
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: undefined, error: undefined });
    try {
      const saved = await ctx.hass.callWS<{ name?: string }>(message);
      const text = ctx.strings.pplSaved.replace("%name%", () => saved?.name ?? "");
      this.set({ busy: false, form: undefined, message: text });
      this.changed();
    } catch (error) {
      this.set({ busy: false, error: refusalText(errorMessage(error), ctx.strings) });
    }
  }
}

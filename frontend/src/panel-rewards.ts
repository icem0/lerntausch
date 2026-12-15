/**
 * The rewards page of the panel (December 2026): "which solved task earns what".
 *
 * One reward on one form: its name, the tasks that earn it, whether a parent
 * confirms, and -- with ChoreOps -- the ChoreOps reward it books. Below it the
 * parent connects every child once with its ChoreOps account and an approver.
 *
 * The writes go through the parent-only commands ``lerntausch/save_reward``,
 * ``lerntausch/delete_reward`` and ``lerntausch/save_choreops_child``; the
 * panel reads the configuration again afterwards. The state is plain data, so
 * the markup (``panel-rewards-view.ts``) is a pure function of it.
 */

import { errorMessage } from "./card-model";
import { fill } from "./panel-labels";
import type { PanelDocument, PanelHass, PanelResolution } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_SAVE_REWARD = "lerntausch/save_reward";
export const CMD_DELETE_REWARD = "lerntausch/delete_reward";
export const CMD_SAVE_CHOREOPS_CHILD = "lerntausch/save_choreops_child";

/** One ChoreOps instance and the names it offers. */
export interface ChoreOpsInstance {
  id: string;
  title: string;
  users: string[];
  rewards: string[];
  approvers: string[];
}

/** One reward as the page shows it. */
export interface RewardItem {
  privilege: string;
  taskIds: string[];
  requireApproval: boolean;
  choreopsReward: string;
  choreopsEntry: string;
  /** The cost override; empty when ChoreOps' own price applies. */
  cost: string;
  /** The entity action behind the reward (set under Configure), if any. */
  device: string;
}

/** One child and its ChoreOps connection. */
export interface ChildConnection {
  childId: string;
  name: string;
  entry: string;
  user: string;
  approver: string;
}

/** Everything the rewards page reads from the document. */
export interface RewardPage {
  installed: boolean;
  instances: ChoreOpsInstance[];
  items: RewardItem[];
  children: ChildConnection[];
}

/** The ChoreOps part of the document (``choreops``). */
export interface PanelChoreOps {
  installed?: boolean;
  entries?: { entry_id?: string; title?: string; users?: string[]; rewards?: string[]; approvers?: string[] }[];
}

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

function names(value: unknown): string[] {
  return Array.isArray(value) ? value.map(text).filter((one) => one !== "") : [];
}

/** Resolve the rewards page from the document. */
export function resolveRewardPage(document?: PanelDocument): RewardPage {
  const choreops = (document?.choreops ?? {}) as PanelChoreOps;
  const instances = (Array.isArray(choreops.entries) ? choreops.entries : []).map((one) => ({
    id: text(one.entry_id),
    title: text(one.title) || text(one.entry_id),
    users: names(one.users),
    rewards: names(one.rewards),
    approvers: names(one.approvers),
  }));
  const choreopsRewards = new Map(
    (document?.choreops_rewards ?? []).map((one) => [text(one.privilege), one]),
  );
  const devices = new Map((document?.rewards ?? []).map((one) => [text(one.privilege), one]));
  const items = (document?.rules ?? []).map((rule) => {
    const privilege = text(rule.privilege);
    const booked = choreopsRewards.get(privilege);
    const device = devices.get(privilege);
    const cost = booked?.cost_override;
    return {
      privilege,
      taskIds: names(rule.task_ids),
      requireApproval: rule.require_approval === true,
      choreopsReward: text(booked?.reward_name),
      choreopsEntry: text(booked?.choreops_entry_id),
      cost: typeof cost === "number" ? String(cost) : "",
      device: device ? `${text(device.entity_id)} (${text(device.action)})` : "",
    };
  });
  const links = new Map((document?.choreops_links ?? []).map((one) => [text(one.child_id), one]));
  const children = (document?.children ?? []).map((child) => {
    const id = text(child.child_id);
    const link = links.get(id);
    return {
      childId: id,
      name: text(child.name) || id,
      entry: text(link?.choreops_entry_id),
      user: text(link?.user_name),
      approver: text(link?.approver_name),
    };
  });
  return { installed: choreops.installed === true, instances, items, children };
}

/** The form of a new or a changed reward. */
export interface RewardForm {
  existing: boolean;
  privilege: string;
  taskIds: string[];
  requireApproval: boolean;
  choreopsReward: string;
  choreopsEntry: string;
  cost: string;
  /** The set picked to take its tasks over. */
  set: string;
}

/** The connection form of one child, while the parent changes it. */
export interface ChildForm {
  entry: string;
  user: string;
  approver: string;
}

/** Everything the rewards page shows besides the document. */
export interface RewardState {
  form?: RewardForm;
  confirmDelete?: string;
  childForms: Record<string, ChildForm>;
  busy: boolean;
  message?: string;
  error?: string;
}

export function emptyRewards(): RewardState {
  return { childForms: {}, busy: false };
}

/** The connection form of a child: the stored one, with sensible first choices. */
export function childForm(state: RewardState, page: RewardPage, child: ChildConnection): ChildForm {
  const open = state.childForms[child.childId];
  if (open) return open;
  const entry = child.entry || page.instances[0]?.id || "";
  const instance = page.instances.find((one) => one.id === entry);
  const user =
    child.user || instance?.users.find((one) => one.toLowerCase() === child.name.toLowerCase()) || "";
  const approver = child.approver || (instance?.approvers.length === 1 ? instance.approvers[0] : "");
  return { entry, user, approver };
}

/** What an action needs from the panel at its moment. */
export interface RewardContext {
  hass?: PanelHass;
  entryId?: string;
  strings: PanelStrings;
  resolution: PanelResolution;
}

/** The rewards page of one panel. */
export class RewardEditor {
  state: RewardState = emptyRewards();

  constructor(
    private readonly render: () => void,
    private readonly changed: () => void,
  ) {}

  private set(patch: Partial<RewardState>): void {
    this.state = { ...this.state, ...patch };
    this.render();
  }

  private patchForm(patch: Partial<RewardForm>): void {
    if (this.state.form) this.set({ form: { ...this.state.form, ...patch } });
  }

  /** A button of the page. */
  action(action: string, element: HTMLElement, ctx: RewardContext): void {
    const page = ctx.resolution.rewardPage;
    const privilege = element.dataset.privilege ?? "";
    if (action === "r-new") {
      const entry = page.instances.length === 1 ? page.instances[0].id : "";
      this.set({
        form: { existing: false, privilege: "", taskIds: [], requireApproval: true, choreopsReward: "", choreopsEntry: entry, cost: "", set: "" },
        message: undefined,
        error: undefined,
      });
    } else if (action === "r-edit") {
      const item = page.items.find((one) => one.privilege === privilege);
      if (!item) return;
      const entry = item.choreopsEntry || (page.instances.length === 1 ? page.instances[0].id : "");
      this.set({ form: { existing: true, ...item, choreopsEntry: entry, set: "" }, message: undefined, error: undefined });
    } else if (action === "r-cancel") this.set({ form: undefined, confirmDelete: undefined });
    else if (action === "r-take-set") this.takeSet(ctx);
    else if (action === "r-clear") this.patchForm({ taskIds: [] });
    else if (action === "r-save") void this.save(ctx);
    else if (action === "r-delete") this.set({ confirmDelete: privilege });
    else if (action === "r-delete-yes") void this.remove(ctx, privilege);
    else if (action === "r-connect") void this.connect(ctx, element.dataset.child ?? "");
  }

  /** A field of the page changed. */
  input(field: string, target: HTMLInputElement | HTMLSelectElement, ctx: RewardContext): void {
    const value = String(target.value ?? "");
    const form = this.state.form;
    if (field === "task" && form) {
      const id = target.dataset.task ?? "";
      const checked = (target as HTMLInputElement).checked;
      const taskIds = form.taskIds.filter((one) => one !== id);
      this.patchForm({ taskIds: checked ? [...taskIds, id] : taskIds });
    } else if (field === "approval") this.patchForm({ requireApproval: value === "yes" });
    else if (["privilege", "choreopsReward", "choreopsEntry", "cost", "set"].includes(field)) {
      // Typing in a field keeps its focus: only the state changes.
      if (form) this.state = { ...this.state, form: { ...form, [field]: value } };
      if (field === "choreopsEntry") this.render();
    } else if (field.startsWith("child-")) {
      const page = ctx.resolution.rewardPage;
      const child = page.children.find((one) => one.childId === target.dataset.child);
      if (!child) return;
      const key = field.slice("child-".length) as keyof ChildForm;
      const current = childForm(this.state, page, child);
      const next = key === "entry" ? { entry: value, user: "", approver: "" } : { ...current, [key]: value };
      this.set({ childForms: { ...this.state.childForms, [child.childId]: next } });
    }
  }

  private takeSet(ctx: RewardContext): void {
    const form = this.state.form;
    const set = ctx.resolution.taskSets.find((one) => one.id === form?.set);
    if (!form || !set) return;
    this.patchForm({ taskIds: [...new Set([...form.taskIds, ...set.taskIds])] });
  }

  private async call(ctx: RewardContext, message: Record<string, unknown>): Promise<boolean> {
    if (!ctx.hass) return false;
    if (ctx.entryId) message.config_entry_id = ctx.entryId;
    this.set({ busy: true, message: undefined, error: undefined });
    try {
      await ctx.hass.callWS(message);
      return true;
    } catch (error) {
      this.set({ error: errorMessage(error) });
      return false;
    } finally {
      this.state = { ...this.state, busy: false };
    }
  }

  private async save(ctx: RewardContext): Promise<void> {
    const form = this.state.form;
    if (!form) return;
    const { strings } = ctx;
    const privilege = form.privilege.trim();
    if (!privilege) return this.set({ error: strings.rwNeedName });
    if (!form.taskIds.length) return this.set({ error: strings.rwNeedTasks });
    const message: Record<string, unknown> = {
      type: CMD_SAVE_REWARD,
      privilege,
      task_ids: form.taskIds,
      require_approval: form.requireApproval,
      choreops_reward: form.choreopsReward,
    };
    if (form.choreopsEntry) message.choreops_entry_id = form.choreopsEntry;
    const cost = form.cost.trim().replace(",", ".");
    if (form.choreopsReward) message.cost_override = cost === "" ? null : Number(cost);
    if (await this.call(ctx, message)) {
      this.set({ form: undefined, message: fill(strings.rwSaved, { name: privilege }) });
      this.changed();
    }
  }

  private async remove(ctx: RewardContext, privilege: string): Promise<void> {
    if (await this.call(ctx, { type: CMD_DELETE_REWARD, privilege })) {
      this.set({ confirmDelete: undefined, form: undefined, message: ctx.strings.rwDeleted });
      this.changed();
    }
  }

  private async connect(ctx: RewardContext, childId: string): Promise<void> {
    const page = ctx.resolution.rewardPage;
    const child = page.children.find((one) => one.childId === childId);
    if (!child) return;
    const form = this.state.childForms[childId] ?? childForm(this.state, page, child);
    const message: Record<string, unknown> = {
      type: CMD_SAVE_CHOREOPS_CHILD,
      child_id: childId,
      user_name: form.user,
      approver_name: form.approver,
    };
    if (form.entry) message.choreops_entry_id = form.entry;
    if (await this.call(ctx, message)) {
      const rest = { ...this.state.childForms };
      delete rest[childId];
      this.set({ childForms: rest, message: fill(ctx.strings.rwConnected, { name: child.name }) });
      this.changed();
    }
  }
}

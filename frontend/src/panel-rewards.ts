/**
 * The rewards page of the panel (December 2026, without tasks since v0.17.0).
 *
 * One reward on one form: its name and -- with ChoreOps -- the ChoreOps reward
 * it books. Which tasks earn it is the exercise's business (``panel-exercises.ts``).
 * Below it the parent connects every child once with its ChoreOps account and an approver.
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
  /** The names of the exercises that give the reward. */
  exercises: string[];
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
  /**
   * The approver of every parent account that has one of its own (v0.19.2).
   *
   * A family with several parents confirms each in their own ChoreOps name:
   * the key is the Home Assistant account of the parent, the value the name
   * ChoreOps sees. A parent without an entry is covered by ``approver``.
   */
  parentApprovers: Record<string, string>;
}

/** One parent account the panel may name an approver for. */
export interface ParentAccount {
  id: string;
  name: string;
}

/** Everything the rewards page reads from the document. */
export interface RewardPage {
  installed: boolean;
  instances: ChoreOpsInstance[];
  items: RewardItem[];
  children: ChildConnection[];
  /**
   * The ids of the children who can earn a reward that books in ChoreOps: the
   * children of the active exercises that give such a reward (v0.18.6). Only
   * they need a ChoreOps connection.
   */
  bookingChildren: string[];
  /** The names the approver field suggests (ChoreOps names no approver itself). */
  approverSuggestions: string[];
  /**
   * The parent accounts a family may name an approver **for** (v0.19.2).
   *
   * With one parent the approver field above already says everything; as soon
   * as two accounts can confirm, the page draws one approver row per account.
   */
  parentAccounts: ParentAccount[];
}

/** The ChoreOps part of the document (``choreops``). */
export interface PanelChoreOps {
  installed?: boolean;
  entries?: { entry_id?: string; title?: string; users?: string[]; rewards?: string[]; approvers?: string[] }[];
  approver_suggestions?: string[];
  parent_accounts?: { user_id?: string; name?: string }[];
}

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

function names(value: unknown): string[] {
  return Array.isArray(value) ? value.map(text).filter((one) => one !== "") : [];
}

/** The stored approvers per parent account, as a table of account to name. */
function storedTable(value: unknown): Record<string, string> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) return {};
  const table: Record<string, string> = {};
  for (const [account, name] of Object.entries(value)) {
    const approver = text(name);
    if (account.trim() !== "" && approver !== "") table[account.trim()] = approver;
  }
  return table;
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
  // The rewards themselves (v0.17.0), and the privileges of rules not yet migrated.
  const privileges = [
    ...names(document?.reward_defs),
    ...(document?.rules ?? []).map((rule) => text(rule.privilege)),
  ].filter((one, index, all) => one !== "" && all.indexOf(one) === index);
  const exercises = document?.exercises ?? [];
  const items = privileges.map((privilege) => {
    const booked = choreopsRewards.get(privilege);
    const device = devices.get(privilege);
    const cost = booked?.cost_override;
    return {
      privilege,
      exercises: exercises.filter((one) => text(one.reward) === privilege).map((one) => text(one.name)),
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
      parentApprovers: storedTable(link?.parent_approvers),
    };
  });
  const booking = new Set(items.filter((item) => item.choreopsReward).map((item) => item.privilege));
  const bookingChildren = children
    .map((child) => child.childId)
    .filter((id) =>
      exercises.some(
        (one) =>
          one.enabled !== false &&
          booking.has(text(one.reward)) &&
          (one.all_children === true || names(one.child_ids).includes(id)),
      ),
    );
  const suggested = ([] as string[]).concat(...instances.map((one) => one.approvers), names(choreops.approver_suggestions));
  const approverSuggestions = suggested.filter((one, index, all) => all.indexOf(one) === index);
  const parentAccounts = (Array.isArray(choreops.parent_accounts) ? choreops.parent_accounts : [])
    .map((one) => ({ id: text(one.user_id), name: text(one.name) || text(one.user_id) }))
    .filter((one) => one.id !== "");
  return {
    installed: choreops.installed === true,
    instances,
    items,
    children,
    bookingChildren,
    approverSuggestions,
    parentAccounts,
  };
}

/** The form of a new or a changed reward. */
export interface RewardForm {
  existing: boolean;
  privilege: string;
  choreopsReward: string;
  choreopsEntry: string;
  cost: string;
}

/** The connection form of one child, while the parent changes it. */
export interface ChildForm {
  entry: string;
  user: string;
  approver: string;
  /**
   * The approver of every parent account, as it is typed (v0.19.2).
   *
   * An account with an empty name has **no** approver of its own again: it is
   * covered by ``approver``. Only the accounts of the page appear here.
   */
  parentApprovers: Record<string, string>;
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
  // ChoreOps names no approver itself: with one parent the field is filled in.
  const one = instance?.approvers.length === 1 ? instance.approvers[0] : "";
  const approver = child.approver || one || (page.approverSuggestions.length === 1 ? page.approverSuggestions[0] : "");
  return { entry, user, approver, parentApprovers: { ...child.parentApprovers } };
}

/**
 * Whether the page names an approver **per parent account**.
 *
 * One parent is fully described by the approver field above; only a family
 * with several accounts that can confirm needs one row per account (v0.19.2).
 * The view and the write ask the same question, so what is shown is sent.
 */
export function perParentApprovers(page: RewardPage): boolean {
  return page.parentAccounts.length > 1;
}

/**
 * The rows of one child's approver table: every account that can confirm.
 *
 * The accounts of the family first (their names are known), then an account a
 * stored approver still names -- so nothing is silently dropped when a parent
 * account is no longer offered.
 */
export function approverRows(page: RewardPage, form: ChildForm): ParentAccount[] {
  const rows = new Map(page.parentAccounts.map((one) => [one.id, one]));
  for (const account of Object.keys(form.parentApprovers))
    if (!rows.has(account)) rows.set(account, { id: account, name: account });
  return [...rows.values()];
}

/** The approvers per parent account as the backend expects them: no empties. */
export function approverTable(form: ChildForm): Record<string, string> {
  const table: Record<string, string> = {};
  for (const [account, name] of Object.entries(form.parentApprovers)) {
    const approver = name.trim();
    if (account !== "" && approver !== "") table[account] = approver;
  }
  return table;
}

/**
 * Marks the block a button has just jumped to (v0.18.8).
 *
 * A tall screen shows the form of the children already, so the scroll moved
 * nothing and the click of *Jetzt verbinden* looked broken. The block is the
 * target of the jump: it gets the focus, and a short ring shows where the jump
 * meant to go. The mark is put on the element, not into the markup -- the page
 * itself does not change, and the next jump starts the ring again.
 */
function mark(target: HTMLElement): void {
  target.focus({ preventScroll: true });
  target.classList.remove("mark");
  void target.offsetWidth; // the reflow is what restarts the animation
  target.classList.add("mark");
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

  /** A button of the page. */
  action(action: string, element: HTMLElement, ctx: RewardContext): void {
    const page = ctx.resolution.rewardPage;
    const privilege = element.dataset.privilege ?? "";
    if (action === "r-new") {
      const entry = page.instances.length === 1 ? page.instances[0].id : "";
      this.set({
        form: { existing: false, privilege: "", choreopsReward: "", choreopsEntry: entry, cost: "" },
        message: undefined,
        error: undefined,
      });
    } else if (action === "r-edit") {
      const item = page.items.find((one) => one.privilege === privilege);
      if (!item) return;
      const entry = item.choreopsEntry || (page.instances.length === 1 ? page.instances[0].id : "");
      const { privilege: name, choreopsReward, cost } = item;
      this.set({ form: { existing: true, privilege: name, choreopsReward, cost, choreopsEntry: entry }, message: undefined, error: undefined });
    } else if (action === "r-cancel") this.set({ form: undefined, confirmDelete: undefined });
    else if (action === "r-save") void this.save(ctx);
    else if (action === "r-delete") this.set({ confirmDelete: privilege });
    else if (action === "r-delete-yes") void this.remove(ctx, privilege);
    else if (action === "r-connect") void this.connect(ctx, element.dataset.child ?? "");
    else if (action === "r-approver") {
      const child = page.children.find((one) => one.childId === element.dataset.child);
      if (!child) return;
      const current = childForm(this.state, page, child);
      const next = { ...current, approver: element.dataset.name ?? "" };
      this.set({ childForms: { ...this.state.childForms, [child.childId]: next }, error: undefined });
    } else if (action === "r-parent-remove") {
      // One parent's own approver is taken away: it is covered by the default.
      const child = page.children.find((one) => one.childId === element.dataset.child);
      const account = element.dataset.account ?? "";
      if (!child || account === "") return;
      const current = childForm(this.state, page, child);
      const parentApprovers = { ...current.parentApprovers, [account]: "" };
      this.set({ childForms: { ...this.state.childForms, [child.childId]: { ...current, parentApprovers } }, error: undefined });
    } else if (action === "r-goto-children") {
      const root = element.getRootNode() as ParentNode;
      const target = root.querySelector<HTMLElement>("#rw-children");
      if (!target) return;
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      mark(target);
    }
  }

  /** A field of the page changed. */
  input(field: string, target: HTMLInputElement | HTMLSelectElement, ctx: RewardContext): void {
    const value = String(target.value ?? "");
    const form = this.state.form;
    if (["privilege", "choreopsReward", "choreopsEntry", "cost"].includes(field)) {
      // Typing in a field keeps its focus: only the state changes.
      if (form) this.state = { ...this.state, form: { ...form, [field]: value } };
      if (field === "choreopsEntry") this.render();
    } else if (field.startsWith("child-")) {
      const page = ctx.resolution.rewardPage;
      const child = page.children.find((one) => one.childId === target.dataset.child);
      if (!child) return;
      const key = field.slice("child-".length);
      const current = childForm(this.state, page, child);
      if (key === "parent") {
        // One approver row of one parent account (v0.19.2): the account comes
        // from the element, and typing keeps the focus of the field.
        const account = target.dataset.account ?? "";
        if (account === "") return;
        const parentApprovers = { ...current.parentApprovers, [account]: value };
        this.state = { ...this.state, childForms: { ...this.state.childForms, [child.childId]: { ...current, parentApprovers } } };
        return;
      }
      const next: ChildForm =
        key === "entry"
          ? { entry: value, user: "", approver: "", parentApprovers: {} }
          : { ...current, [key]: value };
      const childForms = { ...this.state.childForms, [child.childId]: next };
      // Typing the approver keeps the focus of its field: only the state changes.
      if (key === "approver") this.state = { ...this.state, childForms };
      else this.set({ childForms });
    }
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
    const message: Record<string, unknown> = {
      type: CMD_SAVE_REWARD,
      privilege,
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
    if (form.user && !form.approver.trim()) return this.set({ error: ctx.strings.rwNeedApprover });
    const message: Record<string, unknown> = {
      type: CMD_SAVE_CHOREOPS_CHILD,
      child_id: childId,
      user_name: form.user,
      approver_name: form.approver.trim(),
    };
    if (form.entry) message.choreops_entry_id = form.entry;
    if (perParentApprovers(page)) message.parent_approvers = approverTable(form);
    if (await this.call(ctx, message)) {
      const rest = { ...this.state.childForms };
      delete rest[childId];
      this.set({ childForms: rest, message: fill(ctx.strings.rwConnected, { name: child.name }) });
      this.changed();
    }
  }
}

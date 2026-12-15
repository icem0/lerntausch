/**
 * The tests of the rewards page (December 2026): the resolution, the markup and
 * the controller with a fake ``hass`` that answers the three commands.
 */

import { describe, expect, it } from "vitest";

import { type PanelHass, resolvePanel } from "./panel-model";
import {
  CMD_DELETE_REWARD,
  CMD_SAVE_CHOREOPS_CHILD,
  CMD_SAVE_REWARD,
  RewardEditor,
  childForm,
  emptyRewards,
} from "./panel-rewards";
import { renderRewardPage } from "./panel-rewards-view";
import { panelStringsFor } from "./panel-strings";
import { defaultTaskQuery } from "./panel-tasks";
import type { PanelViewState } from "./panel-view";

const DE = panelStringsFor("de");

function resolution(withChoreOps = true) {
  return resolvePanel({
    children: [
      { child_id: "anna", name: "Anna" },
      { child_id: "ben", name: "Ben" },
    ],
    tasks: [
      { task_id: "t1", question: "Eins?" },
      { task_id: "t2", question: "Zwei?" },
    ],
    rules: [{ rule_id: "Tablet", privilege: "Tablet", task_ids: ["t1"], require_approval: true }],
    choreops_rewards: [{ privilege: "Tablet", choreops_entry_id: "co", reward_name: "30 Min Tablet", cost_override: 0 }],
    choreops_links: [{ child_id: "anna", choreops_entry_id: "co", user_name: "Anna", approver_name: "Mama" }],
    task_sets: [{ set_id: "mathe", name: "Mathe", enabled: true, child_ids: [], task_ids: ["t1", "t2"] }],
    choreops: withChoreOps
      ? {
          installed: true,
          entries: [{ entry_id: "co", title: "ChoreOps", users: ["Anna", "Ben"], rewards: ["30 Min Tablet", "Eis"], approvers: ["Mama"] }],
        }
      : { installed: false, entries: [] },
  });
}

function view(rewards = emptyRewards(), withChoreOps = true): PanelViewState {
  return {
    strings: DE,
    resolution: resolution(withChoreOps),
    loading: false,
    tab: "rewards",
    taskQuery: defaultTaskQuery(),
    rewards,
  };
}

function fakeHass() {
  const messages: Array<Record<string, unknown>> = [];
  const hass: PanelHass = {
    callWS: async <T>(message: Record<string, unknown>) => {
      messages.push(message);
      return {} as T;
    },
  };
  return { hass, messages };
}

function element(data: Record<string, string>): HTMLElement {
  return { dataset: data } as unknown as HTMLElement;
}

function field(data: Record<string, string>, value = "", checked = false): HTMLInputElement {
  return { dataset: data, value, checked } as unknown as HTMLInputElement;
}

describe("the rewards page", () => {
  it("reads the reward, its ChoreOps reward and the children's connection", () => {
    const page = resolution().rewardPage;
    expect(page.items[0]).toMatchObject({ privilege: "Tablet", taskIds: ["t1"], choreopsReward: "30 Min Tablet", cost: "0" });
    expect(page.children.map((child) => child.user)).toEqual(["Anna", ""]);
    expect(page.instances[0].rewards).toContain("Eis");
  });

  it("explains the page and names an unconnected child", () => {
    const html = renderRewardPage(view());
    expect(html).toContain("So hängt es zusammen");
    expect(html).toContain("30 Min Tablet");
    expect(html).toContain("Noch nicht mit ChoreOps verbunden: Ben");
    expect(html).toContain("Kinder mit ChoreOps verbinden");
    expect(html).toContain("Administrator");
  });

  it("works without ChoreOps and says so", () => {
    const html = renderRewardPage(view(emptyRewards(), false));
    expect(html).toContain("ChoreOps ist nicht installiert");
    expect(html).not.toContain("Kinder mit ChoreOps verbinden");
  });

  it("suggests the ChoreOps account of the same name and the only approver", () => {
    const page = resolution().rewardPage;
    expect(childForm(emptyRewards(), page, page.children[1])).toEqual({ entry: "co", user: "Ben", approver: "Mama" });
  });

  it("saves a new reward with the tasks of a set and a ChoreOps reward", async () => {
    const { hass, messages } = fakeHass();
    let reloaded = 0;
    const editor = new RewardEditor(() => undefined, () => (reloaded += 1));
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("r-new", element({}), ctx);
    expect(renderRewardPage(view(editor.state))).toContain("Name der Belohnung");
    editor.input("privilege", field({}, "Eis essen"), ctx);
    editor.input("set", field({}, "mathe"), ctx);
    editor.action("r-take-set", element({}), ctx);
    editor.input("task", field({ task: "t2" }, "", false), ctx);
    editor.input("approval", field({}, "no"), ctx);
    editor.input("choreopsReward", field({}, "Eis"), ctx);
    editor.input("cost", field({}, "0"), ctx);
    editor.action("r-save", element({}), ctx);
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[0]).toEqual({
      type: CMD_SAVE_REWARD,
      privilege: "Eis essen",
      task_ids: ["t1"],
      require_approval: false,
      choreops_reward: "Eis",
      choreops_entry_id: "co",
      cost_override: 0,
    });
    expect(editor.state.message).toContain("Eis essen");
    expect(reloaded).toBe(1);
  });

  it("refuses a reward without a task before it calls anything", () => {
    const { hass, messages } = fakeHass();
    const editor = new RewardEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("r-new", element({}), ctx);
    editor.input("privilege", field({}, "Leer"), ctx);
    editor.action("r-save", element({}), ctx);
    expect(messages).toEqual([]);
    expect(editor.state.error).toBe(DE.rwNeedTasks);
  });

  it("deletes after the question and connects a child", async () => {
    const { hass, messages } = fakeHass();
    const editor = new RewardEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("r-delete", element({ privilege: "Tablet" }), ctx);
    expect(renderRewardPage(view(editor.state))).toContain("Belohnung „Tablet“ löschen?");
    editor.action("r-delete-yes", element({ privilege: "Tablet" }), ctx);
    await new Promise((resolve) => setTimeout(resolve, 0));
    editor.action("r-connect", element({ child: "ben" }), ctx);
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages).toEqual([
      { type: CMD_DELETE_REWARD, privilege: "Tablet" },
      { type: CMD_SAVE_CHOREOPS_CHILD, child_id: "ben", user_name: "Ben", approver_name: "Mama", choreops_entry_id: "co" },
    ]);
  });
});

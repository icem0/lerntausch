/**
 * The tests of the rewards page (December 2026): the resolution, the markup and
 * the controller with a fake ``hass`` that answers the three commands.
 *
 * Since AP101 the page names no approver: the parents of the entry are the
 * ones who may confirm, each in their own name.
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

type Assignment = {
  assignment_id: string;
  exercise_id: string;
  child_id: string;
  reward: string;
};

/** The assignments of the exercise "Mathe-Woche" (v0.20.0). */
const ALL: Assignment = {
  assignment_id: "zuteilung-anna-uebung-mathe",
  exercise_id: "uebung-mathe",
  child_id: "anna",
  reward: "Tablet",
};

const BEN: Assignment = {
  assignment_id: "zuteilung-ben-uebung-mathe",
  exercise_id: "uebung-mathe",
  child_id: "ben",
  reward: "Tablet",
};

function resolution(withChoreOps = true, assignments: Assignment[] = [ALL, BEN]) {
  return resolvePanel({
    children: [
      { child_id: "anna", name: "Anna" },
      { child_id: "ben", name: "Ben" },
    ],
    tasks: [
      { task_id: "t1", question: "Eins?" },
      { task_id: "t2", question: "Zwei?" },
    ],
    reward_defs: ["Tablet", "Eis essen"],
    exercises: [{ exercise_id: "uebung-mathe", name: "Mathe-Woche" }],
    assignments,
    choreops_rewards: [{ privilege: "Tablet", choreops_entry_id: "co", reward_name: "30 Min Tablet", cost_override: 0 }],
    choreops_links: [
      {
        child_id: "anna",
        choreops_entry_id: "co",
        user_name: "Anna",
      },
    ],
    task_sets: [{ set_id: "mathe", name: "Mathe", enabled: true, child_ids: [], task_ids: ["t1", "t2"] }],
    choreops: withChoreOps
      ? {
          installed: true,
          entries: [{ entry_id: "co", title: "ChoreOps", users: ["Anna", "Ben"], rewards: ["30 Min Tablet", "Eis"] }],
        }
      : { installed: false, entries: [] },
  });
}

function view(
  rewards = emptyRewards(),
  withChoreOps = true,
  assignments: Assignment[] = [ALL, BEN],
): PanelViewState {
  return {
    strings: DE,
    resolution: resolution(withChoreOps, assignments),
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
    expect(page.items[0]).toMatchObject({ privilege: "Tablet", exercises: ["Mathe-Woche"], choreopsReward: "30 Min Tablet", cost: "0" });
    expect(page.items[1]).toMatchObject({ privilege: "Eis essen", exercises: [] });
    expect(page.children.map((child) => child.user)).toEqual(["Anna", ""]);
    expect(page.instances[0].rewards).toContain("Eis");
  });

  it("explains the page and names an unconnected child", () => {
    const html = renderRewardPage(view());
    expect(html).toContain("So hängt es zusammen");
    expect(html).toContain("30 Min Tablet");
    expect(html).toContain("In LernTausch noch nicht mit ihrem ChoreOps-Konto verknüpft: Ben");
    expect(html).toContain("Kinder mit ChoreOps verbinden");
    expect(html).toContain("Bestätigen darf jedes Elternkonto");
    expect(html).toContain("Gegeben von: Mathe-Woche");
    expect(html).toContain("Noch in keiner Übung");
  });

  it("does not use the class of the task sets (the panel finds that one)", () => {
    // The panel renders the sets of the task page on its own and finds them by
    // their class: a second block with the same name would take the place of
    // the wrong one.
    expect(renderRewardPage(view())).not.toContain("task-sets");
  });

  it("names only the children who can earn a ChoreOps reward (v0.18.6)", () => {
    const html = renderRewardPage(view());
    expect(html).toContain('data-action="r-goto-children"');
    expect(html).toContain('id="rw-children"');
    // Only Anna does the exercise, and Anna is connected: nothing to say.
    const onlyAnna = renderRewardPage(view(emptyRewards(), true, [ALL]));
    expect(onlyAnna).not.toContain("noch nicht mit ihrem ChoreOps-Konto");
    // Ben does the exercise too, but is not connected: the note names him.
    const withBen = renderRewardPage(view(emptyRewards(), true, [ALL, BEN]));
    expect(withBen).toContain("noch nicht mit ihrem ChoreOps-Konto");
    expect(withBen).toContain("Ben");
    // An assignment that gives a reward without ChoreOps booking needs no connection.
    const local = renderRewardPage(view(emptyRewards(), true, [{ ...ALL, reward: "Eis essen" }]));
    expect(local).not.toContain("noch nicht mit ihrem ChoreOps-Konto");
    // Without ChoreOps there is nothing to connect.
    expect(renderRewardPage(view(emptyRewards(), false))).not.toContain("noch nicht mit ihrem ChoreOps-Konto");
  });

  it("names no approver on the rewards page (AP101)", () => {
    const html = renderRewardPage(view());
    expect(html).not.toContain("Genehmiger");
    expect(html).not.toContain("rw-approvers");
    expect(html).not.toContain("data-reward=\"child-approver\"");
    expect(html).not.toContain("data-reward=\"child-parent\"");
    expect(html).not.toContain("data-action=\"r-approver\"");
    expect(html).not.toContain("data-action=\"r-parent-remove\"");
  });

  it("works without ChoreOps and says so", () => {
    const html = renderRewardPage(view(emptyRewards(), false));
    expect(html).toContain("ChoreOps ist nicht installiert");
    expect(html).not.toContain("Kinder mit ChoreOps verbinden");
  });

  it("suggests the ChoreOps account of the same name", () => {
    const page = resolution().rewardPage;
    expect(childForm(emptyRewards(), page, page.children[1])).toEqual({
      entry: "co",
      user: "Ben",
    });
  });

  it("jumps to the form of the children and marks it (v0.18.8)", () => {
    // The report of a family: "ich klicke auf Jetzt verbinden, aber es passiert
    // nichts". On a tall screen the page cannot scroll at all, so the scroll
    // alone is no answer -- the block gets the focus and a short ring.
    const host = document.createElement("div");
    host.innerHTML = renderRewardPage(view());
    document.body.appendChild(host);
    const button = host.querySelector<HTMLElement>('[data-action="r-goto-children"]');
    const target = host.querySelector<HTMLElement>("#rw-children");
    expect(button).toBeTruthy();
    expect(target).toBeTruthy();
    const jumps: unknown[] = [];
    if (target)
      target.scrollIntoView = (options?: boolean | ScrollIntoViewOptions): void => {
        jumps.push(options);
      };
    const { hass } = fakeHass();
    const editor = new RewardEditor(() => undefined, () => undefined);
    editor.action("r-goto-children", button as HTMLElement, { hass, strings: DE, resolution: resolution() });
    expect(jumps).toEqual([{ behavior: "smooth", block: "start" }]);
    expect(target?.classList.contains("mark")).toBe(true);
    // The second click of the same button starts the ring again.
    editor.action("r-goto-children", button as HTMLElement, { hass, strings: DE, resolution: resolution() });
    expect(target?.classList.contains("mark")).toBe(true);
    expect(target?.getAttribute("tabindex")).toBe("-1");
    document.body.innerHTML = "";
  });

  it("saves a new reward with a ChoreOps reward and without tasks", async () => {
    const { hass, messages } = fakeHass();
    let reloaded = 0;
    const editor = new RewardEditor(() => undefined, () => (reloaded += 1));
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("r-new", element({}), ctx);
    expect(renderRewardPage(view(editor.state))).toContain("Name der Belohnung");
    editor.input("privilege", field({}, "Eis essen"), ctx);
    editor.input("choreopsReward", field({}, "Eis"), ctx);
    editor.input("cost", field({}, "0"), ctx);
    editor.action("r-save", element({}), ctx);
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[0]).toEqual({
      type: CMD_SAVE_REWARD,
      privilege: "Eis essen",
      choreops_reward: "Eis",
      choreops_entry_id: "co",
      cost_override: 0,
    });
    expect(editor.state.message).toContain("Eis essen");
    expect(reloaded).toBe(1);
  });

  it("refuses a reward without a name before it calls anything", () => {
    const { hass, messages } = fakeHass();
    const editor = new RewardEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("r-new", element({}), ctx);
    editor.action("r-save", element({}), ctx);
    expect(messages).toEqual([]);
    expect(editor.state.error).toBe(DE.rwNeedName);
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
      { type: CMD_SAVE_CHOREOPS_CHILD, child_id: "ben", user_name: "Ben", choreops_entry_id: "co" },
    ]);
  });

  it("connects a child without naming an approver (AP101)", async () => {
    const { hass, messages } = fakeHass();
    const editor = new RewardEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("r-connect", element({ child: "ben" }), ctx);
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages).toEqual([
      { type: CMD_SAVE_CHOREOPS_CHILD, child_id: "ben", user_name: "Ben", choreops_entry_id: "co" },
    ]);
    expect(messages[0]).not.toHaveProperty("approver_name");
    expect(messages[0]).not.toHaveProperty("parent_approvers");
  });
});

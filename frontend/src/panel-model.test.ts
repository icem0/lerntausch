/**
 * The tests of the resolution of the document into what the panel shows (AP21, **AP80**).
 *
 * The panel reads the **configuration** of the entry -- the one the WebSocket
 * command ``lerntausch/get_config`` returns. The resolution is a pure function
 * of that document, so it can be tested without a browser.
 *
 * What is checked here:
 *
 *  * a document becomes the eight lists the panel shows;
 *  * the rules name their tasks by their questions, not by their slugs;
 *  * the rewards, the ChoreOps mappings and the ChoreOps rewards are part of
 *    the picture -- they are configuration too (**AP79**);
 *  * a document that is not one shows nothing.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import { type PanelDocument, resolvePanel } from "./panel-model";
import { panelStringsFor } from "./panel-strings";

/** The configuration of an entry: two children, two tasks, a rule and a reward. */
function configDocument(): PanelDocument {
  return {
    children: [
      {
        child_id: "anna",
        name: "Anna",
        grade: 5,
        birth_year: 2015,
        school_type: "gymnasium",
        ha_user_id: "u-anna",
      },
      {
        child_id: "bob",
        name: "Bob",
        grade: 3,
        birth_year: 2017,
        school_type: "mittelschule",
        ha_user_id: null,
      },
    ],
    tasks: [
      { task_id: "math-7-3", kind: "math", question: "7 - 3 = ?", grade: 3 },
      { task_id: "vocab-house", kind: "vocab", question: "house" },
    ],
    rules: [
      {
        rule_id: "rule-screen",
        privilege: "screen_time",
        task_ids: ["math-7-3", "vocab-house", "unknown-task"],
        max_attempts: 3,
        expiry_minutes: 45,
        lockout_minutes: 20,
        require_approval: true,
      },
    ],
    rewards: [
      {
        privilege: "screen_time",
        entity_id: "switch.tv",
        action: "turn_on",
        value: null,
        revert_action: "turn_off",
      },
    ],
    choreops_links: [
      {
        child_id: "anna",
        choreops_entry_id: "choreops-1",
        privilege: "screen_time",
        user_name: "Anna",
        reward_name: "Bildschirmzeit",
        cost_override: 0,
        bonus_name: null,
      },
    ],
    choreops_rewards: [
      {
        privilege: "garden",
        choreops_entry_id: "choreops-1",
        reward_name: "Garten",
        cost_override: 10,
      },
    ],
    parents: [
      {
        parent_id: "u-mama",
        ha_user_id: "u-mama",
        notify_service: "notify.mobile_app_mama",
        notify_enabled: true,
        notify_active: true,
        own_view: false,
      },
    ],
    repair_issues: ["rule_task_ids_without_task: unknown-task"],
  };
}

describe("the resolution of the document (AP21, AP80)", () => {
  it("turns the document into the lists the panel shows", () => {
    const resolution = resolvePanel(configDocument());
    expect(resolution.isParent).toBe(true);
    expect(resolution.children.length).toBe(2);
    expect(resolution.tasks.length).toBe(2);
    expect(resolution.rules.length).toBe(1);
    expect(resolution.rewards.length).toBe(1);
    expect(resolution.choreopsLinks.length).toBe(1);
    expect(resolution.choreopsRewards.length).toBe(1);
    expect(resolution.parents.length).toBe(1);
  });

  it("names the account, the class, the birth year and the school type", () => {
    const [anna, bob] = resolvePanel(configDocument()).children;
    expect(anna.name).toBe("Anna");
    expect(anna.account).toBe("u-anna");
    expect(anna.grade).toBe(5);
    expect(anna.birthYear).toBe(2015);
    expect(anna.schoolType).toBe("gymnasium");
    // A child without a linked account has none -- not an empty string of a
    // missing key, but an empty account.
    expect(bob.account).toBe("");
  });

  it("names the question, the kind and the class of a task", () => {
    const [math, vocab] = resolvePanel(configDocument()).tasks;
    expect(math.question).toBe("7 - 3 = ?");
    expect(math.kind).toBe("math");
    expect(math.grade).toBe(3);
    // A task without a class of its own has none.
    expect(vocab.grade).toBeUndefined();
  });

  it("names the privilege, the tasks and the budgets of a rule", () => {
    const [rule] = resolvePanel(configDocument()).rules;
    expect(rule.privilege).toBe("screen_time");
    expect(rule.maxAttempts).toBe(3);
    expect(rule.expiryMinutes).toBe(45);
    expect(rule.lockoutMinutes).toBe(20);
    expect(rule.requiresApproval).toBe(true);
  });

  it("names the tasks of a rule by their questions", () => {
    const [rule] = resolvePanel(configDocument()).rules;
    expect(rule.tasks).toEqual(["7 - 3 = ?", "house", "unknown-task"]);
  });

  it("names the entity action of a reward", () => {
    const [reward] = resolvePanel(configDocument()).rewards;
    expect(reward.privilege).toBe("screen_time");
    expect(reward.entity).toBe("switch.tv");
    expect(reward.action).toBe("turn_on");
    expect(reward.revert).toBe("turn_off");
    // A reward without a value has none -- not an empty string of a missing key.
    expect(reward.value).toBe("");
  });

  it("names the ChoreOps names of a mapping", () => {
    const [link] = resolvePanel(configDocument()).choreopsLinks;
    expect(link.child).toBe("anna");
    expect(link.privilege).toBe("screen_time");
    expect(link.user).toBe("Anna");
    expect(link.reward).toBe("Bildschirmzeit");
    // A cost of zero is a real value: a gifted reward.
    expect(link.cost).toBe("0");
  });

  it("names the ChoreOps reward of a privilege", () => {
    const [reward] = resolvePanel(configDocument()).choreopsRewards;
    expect(reward.privilege).toBe("garden");
    expect(reward.reward).toBe("Garten");
    expect(reward.cost).toBe("10");
  });

  it("names the account and the switches of a parent", () => {
    const [parent] = resolvePanel(configDocument()).parents;
    expect(parent.account).toBe("u-mama");
    expect(parent.notify).toBe("notify.mobile_app_mama");
    expect(parent.notifyEnabled).toBe(true);
    expect(parent.ownView).toBe(false);
  });

  it("shows a parent without a target as not notified", () => {
    // The switch may be on, but without a target no note reaches the parent --
    // the panel shows what happens, not the switch alone.
    const document = configDocument();
    document.parents = [
      {
        parent_id: "u-papa",
        ha_user_id: "u-papa",
        notify_service: null,
        notify_enabled: true,
        notify_active: false,
        own_view: true,
      },
    ];
    const [parent] = resolvePanel(document).parents;
    expect(parent.notify).toBe("");
    expect(parent.notifyEnabled).toBe(false);
  });

  it("shows an empty configuration for an entry without one", () => {
    const resolution = resolvePanel({
      children: [],
      tasks: [],
      rules: [],
      rewards: [],
      choreops_links: [],
      choreops_rewards: [],
      parents: [],
    });
    expect(resolution.isParent).toBe(true);
    expect(resolution.children).toEqual([]);
  });

  it("survives a document that is not one", () => {
    const resolution = resolvePanel(undefined);
    expect(resolution.isParent).toBe(false);
    expect(resolution.repairIssues).toEqual([]);
  });

  it("keeps the repair notes of the entry", () => {
    const resolution = resolvePanel(configDocument());
    expect(resolution.repairIssues).toEqual(["rule_task_ids_without_task: unknown-task"]);
  });
});

describe("the strings of the panel (AP21)", () => {
  it("answers in German and in English", () => {
    expect(panelStringsFor("de").children).toBe("Kinder");
    expect(panelStringsFor("en").children).toBe("Children");
  });

  it("falls back to English for a language it does not know", () => {
    expect(panelStringsFor("fr").children).toBe("Children");
  });

  it("lets the strings of Home Assistant win", () => {
    const strings = panelStringsFor("de", { children: "Kinder (HA)" });
    expect(strings.children).toBe("Kinder (HA)");
    // The rest is the built-in tree.
    expect(strings.rules).toBe("Regeln");
  });
});

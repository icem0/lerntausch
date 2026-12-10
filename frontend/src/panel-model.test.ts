/**
 * The tests of the resolution of the document into what the panel shows (AP21).
 *
 * The panel reads the rights-filtered document of the entry -- the one the
 * WebSocket command ``lerntausch/get_state`` returns. The resolution is a
 * pure function of that document, so it can be tested without a browser.
 *
 * What is checked here:
 *
 *  * a **parent** document becomes the three lists the panel shows;
 *  * a **child** document becomes the empty state -- a viewer without the
 *    parent's rights sees nothing;
 *  * the rules name their tasks by their questions, not by their slugs.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import {
  type PanelDocument,
  panelStringsFor,
  resolvePanel,
} from "./panel-model";

/** The document of a parent: two children, two tasks and one rule. */
function parentDocument(): PanelDocument {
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
      { task_id: "math-7-3", kind: "math", payload: { question: "7 - 3 = ?", grade: 3 } },
      { task_id: "vocab-house", kind: "vocab", payload: { question: "house" } },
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
    repair_issues: ["rule_task_ids_without_task: unknown-task"],
  };
}

describe("the resolution of the document (AP21)", () => {
  it("turns a parent document into the three lists", () => {
    const resolution = resolvePanel(parentDocument());
    expect(resolution.isParent).toBe(true);
    expect(resolution.children.length).toBe(2);
    expect(resolution.tasks.length).toBe(2);
    expect(resolution.rules.length).toBe(1);
  });

  it("names the account, the class, the birth year and the school type", () => {
    const [anna, bob] = resolvePanel(parentDocument()).children;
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
    const [math, vocab] = resolvePanel(parentDocument()).tasks;
    expect(math.question).toBe("7 - 3 = ?");
    expect(math.kind).toBe("math");
    expect(math.grade).toBe(3);
    // A task without a class of its own has none.
    expect(vocab.grade).toBeUndefined();
  });

  it("names the privilege, the tasks and the budgets of a rule", () => {
    const [rule] = resolvePanel(parentDocument()).rules;
    expect(rule.privilege).toBe("screen_time");
    expect(rule.maxAttempts).toBe(3);
    expect(rule.expiryMinutes).toBe(45);
    expect(rule.lockoutMinutes).toBe(20);
    expect(rule.requiresApproval).toBe(true);
  });

  it("names the tasks of a rule by their questions", () => {
    const [rule] = resolvePanel(parentDocument()).rules;
    expect(rule.tasks).toEqual(["7 - 3 = ?", "house", "unknown-task"]);
  });

  it("shows nothing for a child's document", () => {
    // A child document carries the viewer's own status and challenges -- and
    // neither the children nor the tasks nor the rules.
    const resolution = resolvePanel({
      viewer: "anna",
      status: { child_name: "Anna" },
      open_challenges: [],
    } as unknown as PanelDocument);
    expect(resolution.isParent).toBe(false);
    expect(resolution.children).toEqual([]);
    expect(resolution.tasks).toEqual([]);
    expect(resolution.rules).toEqual([]);
  });

  it("shows an empty configuration for a parent without one", () => {
    const resolution = resolvePanel({ children: [], tasks: [], rules: [] });
    expect(resolution.isParent).toBe(true);
    expect(resolution.children).toEqual([]);
  });

  it("survives a document that is not one", () => {
    const resolution = resolvePanel(undefined);
    expect(resolution.isParent).toBe(false);
    expect(resolution.repairIssues).toEqual([]);
  });

  it("keeps the repair notes of the entry", () => {
    const resolution = resolvePanel(parentDocument());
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

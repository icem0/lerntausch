/**
 * The tests of the view model of the parent card (AP91).
 *
 * The parent card answers two questions: *what waits for me?* and *how is it
 * going?*. The view model turns the dashboard document into the facts of both
 * -- the waiting answers grouped by child (each with the answer the child
 * gave **and what the confirmation unlocks**) and the row of every child.
 */

import { describe, expect, it } from "vitest";

import type { DashboardDocument } from "../ui/base-element";
import { textFor } from "../ui/i18n";
import { buildParentView, groupApprovals } from "./parent-view";

const { phases } = textFor("de");

function document(overrides: Partial<DashboardDocument> = {}): DashboardDocument {
  return {
    role: "parent",
    children: [
      {
        child_id: "ada",
        name: "Ada",
        grade: 5,
        phase: "awaiting_approval",
        level: 3,
        points: 120,
        day_streak: 3,
        today: 2,
        goal: 3,
        badges: [],
      },
      {
        child_id: "bo",
        name: "Bo",
        grade: 3,
        phase: "idle",
        level: 1,
        points: 20,
        day_streak: 0,
        today: 0,
        goal: 3,
        badges: [],
      },
    ],
    pending_approvals: [
      {
        challenge_id: "c1",
        child_id: "ada",
        child_name: "Ada",
        kind: "math",
        question: "7 - 3 = ?",
        given_answer: 4,
        attempts: 1,
        resolved_at: "2026-12-15T16:01:00",
        reward: "Garten",
      },
      {
        challenge_id: "c2",
        child_id: "ada",
        child_name: "Ada",
        kind: "mc",
        question: "Which color is the sky?",
        options: ["blue", "green"],
        given_answer: 1,
        attempts: 2,
        resolved_at: "2026-12-15T16:05:00",
        reward: "Tablet",
      },
    ],
    week: { ada: [1, 0, 2, 1, 3, 0, 2], bo: [0, 0, 0, 1, 0, 0, 0] },
    ...overrides,
  };
}

describe("the view model of the parent card (AP91)", () => {
  it("groups the waiting answers by child", () => {
    const groups = groupApprovals(document().pending_approvals || []);
    expect(groups).toHaveLength(1);
    expect(groups[0].childName).toBe("Ada");
    expect(groups[0].entries).toHaveLength(2);
  });

  it("shows what a confirmation unlocks", () => {
    const groups = groupApprovals(document().pending_approvals || []);
    expect(groups[0].entries[0].reward).toBe("Garten");
    expect(groups[0].entries[0].answer).toBe("4");
  });

  it("reads the answer of a multiple choice task as a text", () => {
    const groups = groupApprovals(document().pending_approvals || []);
    expect(groups[0].entries[1].answer).toBe("green");
  });

  it("counts the waiting answers", () => {
    const view = buildParentView(document(), phases);
    expect(view.pending).toBe(2);
    expect(view.children).toHaveLength(2);
    expect(view.isParent).toBe(true);
  });

  it("knows that a child document is no parent document", () => {
    const view = buildParentView(document({ role: "child" }), phases);
    expect(view.isParent).toBe(false);
    expect(view.groups).toHaveLength(0);
  });

  it("shows the week of every child", () => {
    const view = buildParentView(document(), phases);
    expect(view.children[0].week).toEqual([1, 0, 2, 1, 3, 0, 2]);
    expect(view.children[1].week).toEqual([0, 0, 0, 1, 0, 0, 0]);
  });

  it("shows the state of every child", () => {
    const view = buildParentView(document(), phases);
    expect(view.children[0].phaseLabel).toBe("Wartet auf Freigabe");
    expect(view.children[1].phaseLabel).toBe("Bereit");
    expect(view.children[0].level).toBe(3);
    expect(view.children[0].streak).toBe(3);
  });
});

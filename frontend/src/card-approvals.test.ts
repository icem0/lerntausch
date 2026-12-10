/**
 * The tests of the parent's waiting answers (AP62).
 *
 * The backend lists the answers that wait for a confirmation in the **parent**
 * document (``pending_approvals``); a child document never carries the key --
 * not even for their own answer. This module turns that list into what the
 * card shows: the answers grouped by child, with the facts a parent decides
 * about.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import type { WireApproval, WireState } from "./card-model";
import { answerText, resolveApprovals } from "./card-approvals";

/** One record of the parent's list, as the backend builds it. */
function record(overrides: Partial<WireApproval> = {}): WireApproval {
  return {
    challenge_id: "ch-ada-f8385cda453343f4-0",
    child_id: "ada",
    child_name: "Ada",
    kind: "math",
    question: "7 - 3 = ?",
    given_answer: 4,
    attempts: 1,
    resolved_at: "2026-12-03T16:01:00",
    ...overrides,
  };
}

/** A parent document with the given records. */
function parentDocument(records: WireApproval[]): WireState {
  return { children: [], challenges: [], results: [], pending_approvals: records };
}

describe("the waiting answers of a parent (AP62)", () => {
  it("are grouped by the child they belong to", () => {
    const view = resolveApprovals(
      parentDocument([
        record(),
        record({ challenge_id: "ch-bo-1", child_id: "bo", child_name: "Bo" }),
        record({ challenge_id: "ch-ada-2", child_id: "ada", child_name: "Ada" }),
      ]),
    );
    expect(view.present).toBe(true);
    expect(view.groups.map((group) => group.childId)).toEqual(["ada", "bo"]);
    expect(view.groups[0].childName).toBe("Ada");
    // Both answers of Ada stay in her group, in the order they came in.
    expect(view.groups[0].entries.map((entry) => entry.challengeId)).toEqual([
      "ch-ada-f8385cda453343f4-0",
      "ch-ada-2",
    ]);
  });

  it("show the question, the given answer and the attempts", () => {
    const view = resolveApprovals(parentDocument([record()]));
    const entry = view.groups[0].entries[0];
    expect(entry.challengeId).toBe("ch-ada-f8385cda453343f4-0");
    expect(entry.question).toBe("7 - 3 = ?");
    expect(entry.answer).toBe("4");
    expect(entry.attempts).toBe(1);
    expect(entry.resolvedAt).toBe("2026-12-03T16:01:00");
  });

  it("are empty when the parent has nothing to decide about", () => {
    // The key is there -- an empty list, not a missing key.
    const view = resolveApprovals(parentDocument([]));
    expect(view.present).toBe(true);
    expect(view.groups).toEqual([]);
  });

  it("are nothing at all in the document of a child", () => {
    // A child may not see a waiting answer, not even their own.
    const view = resolveApprovals({
      viewer: "ada",
      status: { child_name: "Ada" },
      open_challenges: [],
    });
    expect(view.present).toBe(false);
    expect(view.groups).toEqual([]);
  });

  it("drop a record without a challenge id", () => {
    // A button without a challenge id would decide about nothing.
    const view = resolveApprovals(parentDocument([record({ challenge_id: undefined })]));
    expect(view.groups).toEqual([]);
  });
});

describe("the answer the child gave (AP62)", () => {
  it("shows the wording of the chosen option of a multiple-choice task", () => {
    // The state holds the **index** of the option -- the parent reads the
    // wording, not the number.
    expect(answerText([1], ["blue", "green"])).toBe("green");
    expect(answerText(0, ["blue", "green"])).toBe("blue");
  });

  it("shows the raw value when the index does not fit the options", () => {
    expect(answerText([7], ["blue", "green"])).toBe("7");
    expect(answerText(["blue"], ["blue", "green"])).toBe("blue");
  });

  it("shows a number of a math task as it is", () => {
    expect(answerText(4)).toBe("4");
    expect(answerText(4.5)).toBe("4.5");
  });

  it("shows a text of a vocabulary task", () => {
    expect(answerText("Haus")).toBe("Haus");
  });

  it("shows the chosen option of a record of the list", () => {
    const view = resolveApprovals(
      parentDocument([
        record({
          kind: "mc",
          question: "Which color is the sky?",
          options: ["blue", "green"],
          given_answer: [1],
        }),
      ]),
    );
    expect(view.groups[0].entries[0].answer).toBe("green");
  });
});

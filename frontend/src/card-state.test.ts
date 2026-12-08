/**
 * The tests of the card model (AP47).
 *
 * They run the **real** logic -- the exported ``resolveCardState`` -- and not a
 * copy of it, so the cross-child rules are checked where they live. The
 * B1 case (a parent viewer, two children, two open challenges) is the one the
 * audit calls a data leak: the card must show the challenge of the child it
 * is configured for and never the one of the other child.
 *
 * Run them with ``npm test`` (vitest); ``npm run check`` type-checks them
 * together with the sources.
 */

import { describe, expect, it } from "vitest";

import type { WireState } from "./card-model";
import { resolveCardState } from "./card-state";

/** One challenge of the parent document (the whole state). */
function challenge(
  challengeId: string,
  childId: string,
  question: string,
  attemptsUsed = 0,
): NonNullable<WireState["challenges"]>[number] {
  return {
    challenge_id: challengeId,
    child_id: childId,
    task: { kind: "math", payload: { question } },
    attempts_used: attemptsUsed,
    max_attempts: 3,
  };
}

/** The parent document: every child, every challenge. */
function parentDocument(challenges: NonNullable<WireState["challenges"]>): WireState {
  return {
    children: [
      { child_id: "ada", name: "Ada", grade: 5 },
      { child_id: "bob", name: "Bob", grade: 6 },
    ],
    challenges,
    results: [],
  };
}

describe("resolveCardState", () => {
  it("shows the configured child's challenge, not the other child's (B1)", () => {
    const state = parentDocument([
      challenge("ch-ada-1", "ada", "Ada-Frage"),
      challenge("ch-bob-1", "bob", "Bob-Frage"),
    ]);
    const resolved = resolveCardState(state, "ada");
    expect(resolved.role).toBe("parent");
    expect(resolved.childId).toBe("ada");
    expect(resolved.challenge?.id).toBe("ch-ada-1");
    expect(resolved.challenge?.question).toBe("Ada-Frage");
    expect(resolved.challenge?.question).not.toBe("Bob-Frage");
  });

  it("shows no challenge when the configured child has none", () => {
    const state = parentDocument([
      challenge("ch-ada-1", "ada", "Ada-Frage"),
      challenge("ch-bob-1", "bob", "Bob-Frage"),
    ]);
    // The card is configured for Ada, whose challenge is already graded.
    const resolved = resolveCardState(
      { ...state, results: [{ challenge_id: "ch-ada-1", child_id: "ada", correct: true }] },
      "ada",
    );
    expect(resolved.challenge).toBeUndefined();
  });

  it("ignores the results of the other child", () => {
    const state = parentDocument([challenge("ch-ada-1", "ada", "Ada-Frage")]);
    // A result of another child must not hide Ada's open challenge.
    const resolved = resolveCardState(
      { ...state, results: [{ challenge_id: "ch-bob-1", child_id: "bob", correct: true }] },
      "ada",
    );
    expect(resolved.challenge?.id).toBe("ch-ada-1");
  });

  it("follows the viewer in the child view, not the configuration", () => {
    // A child sees a document that holds their own data only -- the
    // configuration may name another child and must not win over the viewer.
    const state: WireState = {
      viewer: "bob",
      open_challenges: [{ challenge_id: "ch-bob-1", kind: "math", question: "Bob-Frage" }],
    };
    const resolved = resolveCardState(state, "ada");
    expect(resolved.role).toBe("child");
    expect(resolved.childId).toBe("bob");
    expect(resolved.challenge?.id).toBe("ch-bob-1");
  });

  it("never lets a child offer a challenge", () => {
    const state: WireState = {
      viewer: "bob",
      open_challenges: [],
    };
    const resolved = resolveCardState(state, "bob");
    expect(resolved.canOffer).toBe(false);
  });

  it("offers only for a child that exists", () => {
    const state = parentDocument([challenge("ch-ada-1", "ada", "Ada-Frage")]);
    expect(resolveCardState(state, "ada").canOffer).toBe(true);
    expect(resolveCardState(state, "carl").canOffer).toBe(false);
  });

  it("offers nothing without a configured child", () => {
    // Without a configuration the card does not know which child it is for --
    // it may not offer for an arbitrary one.
    const state = parentDocument([challenge("ch-ada-1", "ada", "Ada-Frage")]);
    const resolved = resolveCardState(state, undefined);
    expect(resolved.childId).toBeUndefined();
    expect(resolved.canOffer).toBe(false);
    expect(resolved.challenge).toBeUndefined();
  });

  it("shows nothing for a document that fits neither view", () => {
    const resolved = resolveCardState({}, "ada");
    expect(resolved.role).toBe("unknown");
    expect(resolved.challenge).toBeUndefined();
    expect(resolved.canOffer).toBe(false);
  });

  it("ignores a challenge without an id", () => {
    const state: WireState = {
      viewer: "bob",
      open_challenges: [{ challenge_id: "", kind: "math", question: "?" }],
    };
    expect(resolveCardState(state, "bob").challenge).toBeUndefined();
  });
});

describe("resolveCardState -- the person data (AP35)", () => {
  it("reads the name, the class and the school type from the child view", () => {
    const state: WireState = {
      viewer: "ada",
      status: {
        child_name: "Ada",
        grade: 5,
        school_type: "gymnasium",
        locked_until: null,
      },
      open_challenges: [],
    };
    const resolved = resolveCardState(state, "ada");
    expect(resolved.status?.name).toBe("Ada");
    expect(resolved.status?.grade).toBe(5);
    expect(resolved.status?.schoolType).toBe("gymnasium");
  });

  it("reads the person data of the configured child in the parent view", () => {
    const state: WireState = {
      children: [
        { child_id: "ada", name: "Ada", grade: 5, school_type: "gymnasium" },
        { child_id: "bob", name: "Bob", grade: 6, school_type: "realschule" },
      ],
    };
    const resolved = resolveCardState(state, "ada");
    expect(resolved.status?.name).toBe("Ada");
    expect(resolved.status?.grade).toBe(5);
    expect(resolved.status?.schoolType).toBe("gymnasium");
  });

  it("shows no person data of another child", () => {
    const state: WireState = {
      children: [
        { child_id: "ada", name: "Ada", grade: 5 },
        { child_id: "bob", name: "Bob", grade: 6 },
      ],
    };
    const resolved = resolveCardState(state, "ada");
    expect(resolved.status?.name).toBe("Ada");
    expect(resolved.status?.name).not.toBe("Bob");
  });
});

describe("resolveCardState -- the multiple-choice options (AP35)", () => {
  it("offers the options of the child's own challenge", () => {
    const state: WireState = {
      viewer: "ada",
      open_challenges: [
        {
          challenge_id: "ch-ada-mc-1-0",
          kind: "mc",
          question: "Which one is red?",
          options: ["red", "blue"],
        },
      ],
    };
    const resolved = resolveCardState(state, "ada");
    expect(resolved.challenge?.options).toEqual(["red", "blue"]);
  });

  it("offers the options of the configured child in the parent view", () => {
    const state = parentDocument([
      {
        challenge_id: "ch-ada-mc-1-0",
        child_id: "ada",
        task: {
          kind: "mc",
          payload: { question: "Which one is red?", options: ["red", "blue"] },
        },
      },
    ]);
    const resolved = resolveCardState(state, "ada");
    expect(resolved.challenge?.options).toEqual(["red", "blue"]);
  });

  it("ignores the options of the other child", () => {
    const state = parentDocument([
      challenge("ch-ada-mc-1-0", "ada", "Ada-Frage"),
      {
        challenge_id: "ch-bob-mc-1-0",
        child_id: "bob",
        task: {
          kind: "mc",
          payload: { question: "Bob-Frage", options: ["rot", "blau"] },
        },
      },
    ]);
    const resolved = resolveCardState(state, "ada");
    expect(resolved.challenge?.id).toBe("ch-ada-mc-1-0");
    expect(resolved.challenge?.options).toBeUndefined();
  });
});

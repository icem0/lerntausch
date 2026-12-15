/**
 * The tests of the markup of the card (AP50).
 *
 * The audit found a card that is hard to use on a tablet: buttons that are too
 * small for a finger, an answer field without a numeric keyboard, a verdict a
 * screen reader never announces -- and a render that throws away the cursor
 * position of the child who is typing.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import { type CardViewState, renderCard, renderKey } from "./card-view";
import { pickerDescription, stringsFor } from "./card-model";
import { STYLE } from "./card-style";
import { schoolTypeLabel } from "./card-school";

/** A card state with an open question and a draft in the answer field. */
function view(overrides: Partial<CardViewState> = {}): CardViewState {
  return {
    strings: stringsFor("en"),
    challenge: { id: "ch-1", question: "How much is 3 plus 4?", kind: "math" },
    unlocked: true,
    canOffer: false,
    busy: false,
    draft: "",
    language: "en",
    ...overrides,
  };
}

describe("the answer field (AP50)", () => {
  it("is a numeric field with a label and no autofill", () => {
    const html = renderCard(view());
    expect(html).toContain('inputmode="numeric"');
    expect(html).toContain('aria-label="Answer"');
    expect(html).toContain('autocomplete="off"');
  });

  it("labels the PIN field, too", () => {
    const html = renderCard(view({ unlocked: false }));
    // The label says what the PIN is: a display guard, not a right (AP41).
    expect(html).toContain('aria-label="PIN (display guard only)"');
    expect(html).toContain('autocomplete="off"');
  });
});

describe("the verdict (AP50)", () => {
  it("is announced by a screen reader", () => {
    const html = renderCard(view({ verdict: true }));
    expect(html).toContain('role="status"');
    expect(html).toContain('aria-live="polite"');
  });

  it("is announced when it is wrong, too", () => {
    const html = renderCard(view({ verdict: false }));
    expect(html).toContain('role="status"');
    expect(html).toContain("Not quite");
  });
});

describe("the touch targets (AP50)", () => {
  it("are at least 44 pixels tall", () => {
    // WCAG 2.5.8 asks for 44px; the buttons were 38px.
    expect(STYLE).toContain("min-height: 44px");
  });
});

describe("the school type labels (AP50)", () => {
  it("follow the language of the interface", () => {
    expect(schoolTypeLabel("mittelschule", "de")).toBe("Mittelschule");
    expect(schoolTypeLabel("mittelschule", "en")).toBe("Secondary school");
    expect(schoolTypeLabel("gymnasium", "en")).toBe("Gymnasium");
  });

  it("show an unknown key unchanged", () => {
    expect(schoolTypeLabel("hochschule", "de")).toBe("hochschule");
  });

  it("are rendered in the language of the interface", () => {
    const state = {
      ...view(),
      status: { phase: "idle", locked: false, grade: 5, schoolType: "mittelschule" },
    };
    expect(renderCard({ ...state, language: "en" })).toContain("Secondary school");
    expect(renderCard({ ...state, language: "de" })).toContain("Mittelschule");
  });
});

describe("the picker description (AP50)", () => {
  it("follows the language of the browser", () => {
    expect(pickerDescription("de")).toContain("LernTausch-Kindes");
    expect(pickerDescription("en")).toContain("LernTausch child");
  });
});

describe("the render key (AP50)", () => {
  it("does not change when the draft changes", () => {
    // The draft is what the child types; a render that replaces the answer
    // field would throw away the cursor position and the focus.
    expect(renderKey(view({ draft: "7" }))).toBe(renderKey(view({ draft: "" })));
  });

  it("changes when the challenge changes", () => {
    const other = view({ challenge: { id: "ch-2", question: "What is 2 plus 2?" } });
    expect(renderKey(other)).not.toBe(renderKey(view()));
  });

  it("changes when the verdict changes", () => {
    expect(renderKey(view({ verdict: true }))).not.toBe(renderKey(view()));
  });
});

describe("the waiting answers of a parent (AP62)", () => {
  /** A card state with one waiting answer. */
  function parentView(overrides: Partial<CardViewState> = {}): CardViewState {
    return view({
      approvals: {
        present: true,
        groups: [
          {
            childId: "ada",
            childName: "Ada",
            entries: [
              {
                challengeId: "ch-ada-0",
                childId: "ada",
                childName: "Ada",
                question: "7 - 3 = ?",
                answer: "4",
                attempts: 1,
                resolvedAt: "2026-12-03T16:01:00",
              },
            ],
          },
        ],
      },
      ...overrides,
    });
  }

  it("lists the answer of every child with its two decisions", () => {
    const html = renderCard(parentView());
    expect(html).toContain("Open approvals");
    expect(html).toContain("Ada");
    expect(html).toContain("7 - 3 = ?");
    expect(html).toContain("Answer: 4");
    expect(html).toContain("Attempt 1");
    expect(html).toContain('data-action="approve"');
    expect(html).toContain('data-action="deny"');
    expect(html).toContain('data-challenge="ch-ada-0"');
  });

  it("announces the outcome of a decision", () => {
    // The result of a decision is read out by a screen reader.
    const html = renderCard(parentView({ decision: "Answer approved." }));
    expect(html).toContain('role="status"');
    expect(html).toContain('aria-live="polite"');
    expect(html).toContain("Answer approved.");
  });

  it("offers the decisions as buttons of the shared size", () => {
    // WCAG 2.5.8 asks for 44px -- the shared rule of the card covers every
    // button, and there is no smaller variant for the decisions.
    const html = renderCard(parentView());
    expect(html).toContain("min-height: 44px");
    expect(html).not.toContain("min-height: 38px");
  });

  it("names the answer the buttons belong to", () => {
    // A list of answers with two buttons each would offer the same name a
    // dozen times.
    const html = renderCard(parentView());
    expect(html).toContain('aria-label="Approve: 7 - 3 = ?"');
    expect(html).toContain('aria-label="Deny: 7 - 3 = ?"');
  });

  it("disables the decisions while a decision runs", () => {
    const html = renderCard(parentView({ busy: true }));
    expect(html).toContain("disabled");
  });

  it("says that nothing waits when the list is empty", () => {
    const html = renderCard(view({ approvals: { present: true, groups: [] } }));
    expect(html).toContain("No open approvals.");
  });

  it("says nothing when the document carries no list", () => {
    // A child document carries none -- the card says nothing about it.
    const html = renderCard(view({ approvals: { present: false, groups: [] } }));
    expect(html).not.toContain("Open approvals");
    expect(html).not.toContain("No open approvals.");
  });

  it("shows nothing while the PIN gate is closed", () => {
    // The gate covers the whole card (AP41).
    const html = renderCard(parentView({ unlocked: false }));
    expect(html).not.toContain("Open approvals");
    expect(html).not.toContain("7 - 3 = ?");
  });
});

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
import { STYLE, pickerDescription, schoolTypeLabel, stringsFor } from "./card-model";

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

/**
 * The tests of the card strings in the backend translations (AP52/AP89).
 *
 * The strings of the cards live in the **backend translations** of the
 * integration -- the block ``selector.card.options`` -- and the frontend reads
 * them back through ``hass.loadBackendTranslation``. The two language files
 * therefore have to carry the same keys: a key that is missing in one of them
 * is a card that shows the built-in fallback in that language only.
 *
 * The test goes one step further than "the same keys": **every** string the
 * cards ask for has to be there -- a key that the code names and the file
 * does not carry is a card that shows an English (or German) text in a
 * French dashboard.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import de from "../../custom_components/lerntausch/translations/de.json";
import en from "../../custom_components/lerntausch/translations/en.json";
import { PHASE_NAMES, STRING_NAMES } from "./ui/i18n";

/** The keys of the card strings of one language file. */
function cardKeys(file: { selector?: { card?: { options?: Record<string, string> } } }): string[] {
  return Object.keys(file.selector?.card?.options ?? {}).sort();
}

describe("the card strings in the backend translations (AP52/AP89)", () => {
  it("are the same in both languages", () => {
    expect(cardKeys(en)).toEqual(cardKeys(de));
  });

  it("carry every string the cards ask for", () => {
    const wanted = [...Object.values(STRING_NAMES), ...Object.values(PHASE_NAMES)];
    for (const key of wanted) {
      expect(en.selector?.card?.options?.[key as "level"]).toBeTruthy();
      expect(de.selector?.card?.options?.[key as "level"]).toBeTruthy();
    }
  });

  it("carry the strings of the waiting answers", () => {
    const options = en.selector?.card?.options ?? {};
    for (const key of ["approvals", "approve", "deny", "no_approvals", "approved", "denied_answer"]) {
      expect(options[key as keyof typeof options]).toBeTruthy();
    }
    const german = de.selector?.card?.options ?? {};
    for (const key of ["approvals", "approve", "deny", "no_approvals", "approved", "denied_answer"]) {
      expect(german[key as keyof typeof german]).toBeTruthy();
    }
  });

  it("name the approvals in the language of the file", () => {
    expect(en.selector?.card?.options?.approvals).toBe("Open approvals");
    expect(de.selector?.card?.options?.approvals).toBe("Offene Freigaben");
  });

  it("carry the two phases the old card forgot (B3)", () => {
    // The backend knows nine phases; the card has to name all of them.
    for (const key of [
      "phases_idle",
      "phases_offered",
      "phases_answered",
      "phases_unlocked",
      "phases_graded",
      "phases_locked_out",
      "phases_expired",
      "phases_awaiting_approval",
      "phases_denied",
    ]) {
      expect(en.selector?.card?.options?.[key as "level"]).toBeTruthy();
      expect(de.selector?.card?.options?.[key as "level"]).toBeTruthy();
    }
  });
});

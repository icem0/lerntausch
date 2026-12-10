/**
 * The tests of the card strings in the backend translations (AP52/AP62).
 *
 * The strings of the card live in the **backend translations** of the
 * integration -- the block ``selector.card.options`` -- and the frontend reads
 * them back through ``hass.loadBackendTranslation``. The two language files
 * therefore have to carry the same keys: a key that is missing in one of them
 * is a card that shows the built-in fallback in that language only.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import de from "../../custom_components/lerntausch/translations/de.json";
import en from "../../custom_components/lerntausch/translations/en.json";

/** The keys of the card strings of one language file. */
function cardKeys(file: { selector?: { card?: { options?: Record<string, string> } } }): string[] {
  return Object.keys(file.selector?.card?.options ?? {}).sort();
}

describe("the card strings in the backend translations (AP52)", () => {
  it("are the same in both languages", () => {
    expect(cardKeys(en)).toEqual(cardKeys(de));
  });

  it("carry the strings of the waiting answers (AP62)", () => {
    const options = en.selector?.card?.options ?? {};
    for (const key of ["approvals", "approve", "deny", "no_approvals", "approved", "denied"]) {
      expect(options[key as keyof typeof options]).toBeTruthy();
    }
    const german = de.selector?.card?.options ?? {};
    for (const key of ["approvals", "approve", "deny", "no_approvals", "approved", "denied"]) {
      expect(german[key as keyof typeof german]).toBeTruthy();
    }
  });

  it("name the approvals in the language of the file", () => {
    expect(en.selector?.card?.options?.approvals).toBe("Open approvals");
    expect(de.selector?.card?.options?.approvals).toBe("Offene Freigaben");
  });
});

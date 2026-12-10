/**
 * The tests of the panel strings in the backend translations (AP21).
 *
 * The strings of the panel live in the **backend translations** of the
 * integration -- the block ``selector.panel.options`` -- and the frontend reads
 * them back through ``hass.loadBackendTranslation``. The two language files
 * therefore have to carry the same keys, and every key the frontend reads has
 * to exist: a key that is missing is a string the panel shows in its built-in
 * fallback only.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import de from "../../custom_components/lerntausch/translations/de.json";
import en from "../../custom_components/lerntausch/translations/en.json";
import { PANEL_STRING_NAMES } from "./panel-i18n";

/** The keys of the panel strings of one language file. */
function panelKeys(file: { selector?: { panel?: { options?: Record<string, string> } } }): string[] {
  return Object.keys(file.selector?.panel?.options ?? {}).sort();
}

describe("the panel strings in the backend translations (AP21)", () => {
  it("are the same in both languages", () => {
    expect(panelKeys(en)).toEqual(panelKeys(de));
  });

  it("carry every string the panel reads", () => {
    const expected = Object.values(PANEL_STRING_NAMES).sort();
    expect(panelKeys(en)).toEqual(expected);
    expect(panelKeys(de)).toEqual(expected);
  });

  it("name the sections of the panel in the language of the file", () => {
    expect(en.selector?.panel?.options?.children).toBe("Children");
    expect(de.selector?.panel?.options?.children).toBe("Kinder");
    expect(en.selector?.panel?.options?.rules).toBe("Rules");
    expect(de.selector?.panel?.options?.rules).toBe("Regeln");
  });
});
